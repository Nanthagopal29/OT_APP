from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST
from django.http import JsonResponse, HttpResponseBadRequest, Http404
from django.core.mail import EmailMultiAlternatives
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.http import Http404
from urllib.parse import urljoin
from django.conf import settings
from django.db.models import Q, DateField
from django.db.models.functions import Cast
from django.utils.dateparse import parse_date
from django.utils.timezone import make_aware, get_current_timezone
from django.template.loader import render_to_string
from datetime import datetime, timedelta
import os, json
from .models import Employeelogin, PasswordOTP, Otstaff, Otdetails, Staffodtls, Staffdtls


# ==========================================
# LOGIN / REGISTRATION
# ==========================================


@csrf_protect
def index(request):
    if request.method == "GET":
        return render(request, "login.html", {"active_tab": "login"})

    form_type = request.POST.get('form_type')

    # -------------------------
    # LOGIN
    # -------------------------
    if form_type == "login":
        code = (request.POST.get("code") or "").strip()
        password = (request.POST.get("password") or "").strip()

        if not code or not password:
            return render(request, "login.html", {
                "login_error": "Code and password are required.",
                "active_tab": "login"
            })

        try:
            code_i, password_i = int(code), int(password)
        except ValueError:
            return render(request, "login.html", {
                "login_error": "Invalid credentials format.",
                "active_tab": "login"
            })

        try:
            user = Employeelogin.objects.using("mssql").get(code=code_i, password=password_i)
        except Employeelogin.DoesNotExist:
            return render(request, "login.html", {
                "login_error": "Incorrect code or password.",
                "active_tab": "login"
            })

        # ✅ Check working status in Staffodtls
        staff = Staffodtls.objects.using("mssql").filter(code=user.code).first()
        if not staff or (staff.status or "").strip().upper() != "WORKING":
            return render(request, "login.html", {
                "login_error": "Access denied. Only active staff can log in.",
                "active_tab": "login"
            })

        # ✅ Create session
        request.session["emp_code"] = user.code
        request.session["emp_name"] = getattr(user, "name", user.code)
        request.session["is_logged_in"] = True
        request.session["is_hod"] = staff.hod == 1
        request.session["is_hr"] = (staff.wunit or "").strip().upper() == "HR"

        return redirect("navi")

    # -------------------------
    # REGISTER (Only WORKING staff)
    # -------------------------
    if form_type == "register":
        username = (request.POST.get("username") or "").strip()
        email = (request.POST.get("email") or "").strip().lower()
        password = (request.POST.get("password") or "").strip()

        if not username or not email or not password:
            return render(request, "login.html", {
                "register_error": "All registration fields are required.",
                "active_tab": "register"
            })

        # Validate numeric code/password
        try:
            code_i = int(username)
        except ValueError:
            return render(request, "login.html", {
                "register_error": "User Code must be numeric.",
                "active_tab": "register"
            })

        try:
            password_i = int(password)
        except ValueError:
            return render(request, "login.html", {
                "register_error": "Password must be numeric.",
                "active_tab": "register"
            })

        # Validate email format
        if "@" not in email or "." not in email:
            return render(request, "login.html", {
                "register_error": "Please enter a valid email address.",
                "active_tab": "register"
            })

        # ✅ Check Staffodtls master for WORKING status
        staff = Staffodtls.objects.using("mssql").filter(code=code_i).first()
        if not staff:
            return render(request, "login.html", {
                "register_error": "Your staff code was not found. Contact HR.",
                "active_tab": "register"
            })

        if (staff.status or "").strip().upper() != "WORKING":
            return render(request, "login.html", {
                "register_error": "Only active staff can register.",
                "active_tab": "register"
            })

        # Prevent duplicate
        if Employeelogin.objects.using("mssql").filter(code=code_i).exists():
            return render(request, "login.html", {
                "register_error": "User already registered. Please log in.",
                "active_tab": "register"
            })

        # ✅ Create new login
        try:
            with transaction.atomic(using="mssql"):
                Employeelogin.objects.using("mssql").create(
                    code=code_i,
                    name=str(staff.name or username),
                    email=email,
                    ot=False,
                    password=password_i,
                )
        except IntegrityError:
            return render(request, "login.html", {
                "register_error": "Database error. Please try again.",
                "active_tab": "register"
            })

        return render(request, "login.html", {
            "success_msg": f"Registration successful for {staff.name or username}. You can now log in.",
            "active_tab": "login"
        })

    return render(request, "login.html", {"login_error": "Invalid request.", "active_tab": "login"})



def navi(request):
    if not request.session.get("is_logged_in"):
        return redirect("index")

    emp_code = request.session.get("emp_code")

    staff = Staffodtls.objects.using("mssql").filter(code=emp_code).first()

    ctx = {
        "emp_code": emp_code,
        "emp_name": request.session.get("emp_name"),
        "is_hod": bool(request.session.get("is_hod", False)),
        "is_hr": bool(request.session.get("is_hr", False)),
        "staff": staff
    }
    return render(request, "nav.html", ctx)


    
def forgot_password(request):
    return render(request, "forget.html")
def get_email_by_code(request):
    code = request.GET.get("code")
    if not code:
        return JsonResponse({"ok": False, "msg": "Missing employee code"})

    try:
        emp = Employeelogin.objects.using('mssql').get(code=code)
        return JsonResponse({"ok": True, "email": emp.email or ""})
    except Employeelogin.DoesNotExist:
        return JsonResponse({"ok": False, "msg": "Employee not found"})

@require_POST
@csrf_protect
def send_otp(request):
    code = (request.POST.get("username") or "").strip()
    email = (request.POST.get("email") or "").strip().lower()
    COMPANY_NAME = "HERO FASHION"

    try:
        code_i = int(code)
    except ValueError:
        return JsonResponse({"ok": False, "msg": "Invalid user code format."}, status=400)

    try:
        user = Employeelogin.objects.using("mssql").get(code=code_i)
    except Employeelogin.DoesNotExist:
        return JsonResponse({"ok": False, "msg": "User not found."}, status=404)

    if not user.email:
        return JsonResponse({"ok": False, "msg": "User email not set in profile."}, status=400)

    if user.email.lower() != email:
        return JsonResponse({"ok": False, "msg": "Provided email does not match user's registered email."}, status=400)

    PasswordOTP.objects.filter(code=code_i, email=email, is_used=False).update(is_used=True)

    TTL_MINUTES = 5
    otp_row = PasswordOTP.create_for(code_i, email, ttl_minutes=TTL_MINUTES)

    context = {
        "otp_code": str(otp_row.otp),
        "ttl_minutes": TTL_MINUTES,
        "company_name": COMPANY_NAME,
        "user_email": email
    }

    html_content = render_to_string("emails/password_otp_html.html", context)
    text_content = (
        f"Your OTP for Password Reset is: {otp_row.otp}.\n"
        f"It is valid for {TTL_MINUTES} minutes.\n"
        "If you did not request this, please ignore this email."
    )

    subject = f"🔒 Your One-Time Code for {COMPANY_NAME} Password Reset"

    msg = EmailMultiAlternatives(
        subject,
        text_content,
        from_email=None,
        to=[email]
    )
    msg.attach_alternative(html_content, "text/html")

    try:
        msg.send(fail_silently=False)
    except Exception as e:
        print(f"Error sending OTP email to {email}: {e}")
        pass

    return JsonResponse({"ok": True, "msg": "OTP sent to your email."})

@require_POST
@csrf_protect
def verify_otp(request):
    code = (request.POST.get("username") or "").strip()
    email = (request.POST.get("email") or "").strip().lower()
    otp = (request.POST.get("otp") or "").strip()

    try:
        code_i = int(code)
    except ValueError:
        return JsonResponse({"ok": False, "msg": "Invalid user code."}, status=400)

    row = PasswordOTP.objects.filter(
        code=code_i, email=email, otp=otp, is_used=False
    ).order_by("-created_at").first()

    if not row:
        return JsonResponse({"ok": False, "msg": "Invalid OTP."}, status=400)

    if timezone.now() > row.expires_at:
        return JsonResponse({"ok": False, "msg": "OTP expired."}, status=400)

    row.is_used = True
    row.save(update_fields=["is_used"])

    request.session["otp_verified_for"] = {"code": code_i, "email": email}
    return JsonResponse({"ok": True, "msg": "OTP verified."})

@require_POST
@csrf_protect
def reset_password(request):
    sess = request.session.get("otp_verified_for")
    if not sess:
        return JsonResponse({"ok": False, "msg": "OTP verification required."}, status=403)

    code_i = int(sess["code"])
    email = sess["email"]

    new_password = (request.POST.get("new_password") or "").strip()
    confirm_password = (request.POST.get("confirm_password") or "").strip()

    if new_password != confirm_password:
        return JsonResponse({"ok": False, "msg": "Passwords do not match."}, status=400)

    try:
        new_password_i = int(new_password)
    except ValueError:
        return JsonResponse({"ok": False, "msg": "Password must be numeric."}, status=400)

    with transaction.atomic(using="mssql"):
        try:
            user = Employeelogin.objects.using("mssql").select_for_update().get(code=code_i, email=email)
        except Employeelogin.DoesNotExist:
            return JsonResponse({"ok": False, "msg": "User not found."}, status=404)
        user.password = new_password_i
        user.save(using="mssql", update_fields=["password"])

    request.session.pop("otp_verified_for", None)
    return JsonResponse({"ok": True, "msg": "Password updated."})



def _normalize_date(date_str: str):
    s = (date_str or '').strip()
    d = parse_date(s)  # accepts YYYY-MM-DD
    if d:
        return d
    for sep in ('-', '/'):
        try:
            return datetime.strptime(s, f"%d{sep}%m{sep}%Y").date()
        except ValueError:
            pass
    raise ValueError(f"Unsupported date format: {s}")  # 400 below

def _parse_hhmm(s: str):
    return datetime.strptime(s, "%H:%M").time()

def _minutes_between(t1, t2):
    a = t1.hour * 60 + t1.minute
    b = t2.hour * 60 + t2.minute
    return b - a


def request_ot(request, code):
    if not request.session.get("is_logged_in"):
        return redirect("index")

    staff = Staffodtls.objects.using("mssql").filter(code=code).first()
    staff_ph = Staffdtls.objects.using("mssql").filter(code=code).first()
    staff_da = Otstaff.objects.using("mssql").filter(code=code).first()

    if not staff:
        raise Http404("Staff not found")

    # ----------------------------
    # ✅ IMAGE FIX (Dynamic Host)
    # ----------------------------
    staff.photo = "/static/images/user.png"  # default fallback

    if staff_ph and staff_ph.photo:
        raw_photo = str(staff_ph.photo).replace("\\", "/")
        filename = os.path.basename(raw_photo)

        if filename:
            # Use same host that user is accessing
            scheme = "https" if request.is_secure() else "http"
            host = request.get_host()  # e.g. 10.1.21.13:7200

            if settings.DEBUG:
                base_url = f"{scheme}://{host}/images/"
            else:
                base_url = f"{scheme}://{host}/all_image/"

            staff.photo = urljoin(base_url, filename)

    # ----------------------------
    # Staff List
    # ----------------------------
    staff_list = Otstaff.objects.using("mssql").filter(code=code)

    return render(request, "req.html", {
        "staff": staff,
        "staff_list": staff_list,
        "staff_ph": staff_ph,
        "staff_da": staff_da,
    })


@require_http_methods(["POST"])
@csrf_protect
def submit_ot(request):
    empid = request.POST.get("code")
    empname = request.POST.get("name")
    wunit = request.POST.get("wunit")
    hod = request.POST.get("hod")
    date_str = request.POST.get("date")
    from_time = request.POST.get("from_time")
    to_time = request.POST.get("to_time")
    purpose_raw = (request.POST.get("purpose") or "").strip()

    if not all([empid, date_str, from_time, to_time]):
        return HttpResponseBadRequest("Missing required fields")

    # ✅ Only allow active/working staff
    staff = Staffodtls.objects.using("mssql").filter(code=empid, status__iexact="WORKING").first()
    if not staff:
        return HttpResponseBadRequest("Inactive or resigned staff cannot submit OT requests.")

    PURPOSE_MAX = 50
    purpose = purpose_raw[:PURPOSE_MAX]

    def parse_time_str(t):
        t = t.strip().upper()
        try:
            if "AM" in t or "PM" in t:
                return datetime.strptime(t, "%I:%M %p").strftime("%H:%M")
            return datetime.strptime(t, "%H:%M").strftime("%H:%M")
        except ValueError:
            raise ValueError(f"Invalid time format: {t}")

    try:
        from_24 = parse_time_str(from_time)
        to_24 = parse_time_str(to_time)
        dt_from = datetime.strptime(f"{date_str} {from_24}", "%Y-%m-%d %H:%M")
        dt_to = datetime.strptime(f"{date_str} {to_24}", "%Y-%m-%d %H:%M")
        if dt_to < dt_from:
            dt_to += timedelta(days=1)
        ot_minutes = int((dt_to - dt_from).total_seconds() // 60)
    except Exception as e:
        return HttpResponseBadRequest(f"Invalid time: {e}")

    ot_time_val = f"{from_time} to {to_time}"

    existing = (
        Otdetails.objects.using("mssql")
        .annotate(otdate_only=Cast("otdate", output_field=DateField()))
        .filter(empid=empid, otdate_only=parse_date(date_str), ot_time=ot_time_val)
    )

    if existing.exists():
        existing.update(purpose=purpose, otmin=str(ot_minutes))
        return JsonResponse({"already": True, "minutes": ot_minutes})

    # Create new OT
    dt_naive = datetime.strptime(f"{date_str} 00:00", "%Y-%m-%d %H:%M")
    otdate_val = make_aware(dt_naive, get_current_timezone())
    applied_now = make_aware(datetime.now(), get_current_timezone())

    is_hod = (staff.hod == 1)
    is_hr = (staff.wunit or "").strip().upper() == "HR"
    has_hod_assigned = bool(staff.hod)

    hod_approval_val = "Approved" if (is_hr or is_hod or not has_hod_assigned) else None

    Otdetails.objects.using("mssql").create(
        empid=empid,
        empname=empname,
        dept=wunit,
        hod=hod,
        purpose=purpose,
        otdate=otdate_val,
        ot_time=ot_time_val,
        otmin=str(ot_minutes),
        applieddate=applied_now,
        hod_approval=hod_approval_val,
    )

    return JsonResponse({
        "already": False,
        "minutes": ot_minutes,
        "date": date_str
    })


# ==========================================
# HOD VIEW — ONLY WORKING STAFF
# ==========================================

def hod(request):
    if not request.session.get("is_logged_in"):
        return redirect("index")

    if not request.session.get("is_hod"):
        return render(request, "hod.html", {"staff": [], "active_tab": "hod"})

    hod_code = request.session.get("emp_code")

    staff_codes = list(
        Staffodtls.objects.using("mssql")
        .filter(hod=hod_code, status__iexact="WORKING")
        .values_list("code", flat=True)
    )

    if not staff_codes:
        return render(request, "hod.html", {"staff": [], "active_tab": "hod"})

    ot_rows = (
        Otdetails.objects.using("mssql")
        .filter(empid__in=staff_codes)
        .exclude(hod_approval__in=["Approved", "Rejected"])
        .values("sl", "empid", "purpose", "otdate", "otmin", "ot_time", "dept")
    )

    # -----------------------------
    # Staff Details Map
    # -----------------------------
    staff_map = {
        str(s.code): {
            "name": s.name or "",
            "cat": s.cat or "",
            "wunit": s.wunit or ""
        }
        for s in Staffodtls.objects.using("mssql")
        .filter(code__in=staff_codes, status__iexact="WORKING")
    }

    # -----------------------------
    # ✅ IMAGE FIX (Dynamic Host)
    # -----------------------------
    scheme = "https" if request.is_secure() else "http"
    host = request.get_host()

    if settings.DEBUG:
        base_url = f"{scheme}://{host}/images/"
    else:
        base_url = f"{scheme}://{host}/all_image/"

    photo_map = {}

    for s in Staffdtls.objects.using("mssql").filter(code__in=staff_codes).values("code", "photo"):
        raw = s.get("photo") or ""
        if raw:
            filename = os.path.basename(str(raw).replace("\\", "/"))
            if filename:
                photo_map[str(s["code"])] = urljoin(base_url, filename)

    # -----------------------------
    # Final List
    # -----------------------------
    items = []

    for r in ot_rows:
        empid = str(r["empid"]).strip()
        sdata = staff_map.get(empid)

        if not sdata:
            continue

        ot_time = r.get("ot_time") or ""
        ftime, ttime = ot_time.split(" to ") if " to " in ot_time else ("", "")

        items.append({
            "sl": r["sl"],
            "code": empid,
            "name": sdata["name"],
            "dept": sdata["wunit"],
            "cat": sdata["cat"],
            "purpose": r["purpose"],
            "date": r["otdate"].strftime("%d-%m-%Y") if r["otdate"] else "",
            "fromtime": ftime,
            "totime": ttime,
            "otmin": int(r["otmin"] or 0),
            "photo": photo_map.get(empid, "/static/images/user.png"),
        })

    return render(request, "hod.html", {
        "staff": items,
        "active_tab": "hod"
    })





def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except Exception:
        return None

def _is_ajax(request):
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"

def _bad_request(msg):
    return JsonResponse({"status": "error", "message": msg}, status=400)

@csrf_protect
@require_POST
def hod_approve(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")
    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    remark = data.get("remark", "")
    if not sl:
        return _bad_request("Missing sl")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hod_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        # ❌ No longer overwrite obj.hod
        obj.hod_approval = "Approved"
        obj.hod_remark = remark[:50] if remark else None
        if obj.otmin:
            obj.hod_approvedot = str(obj.otmin)
        obj.hodapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({"status": "success", "message": "Approved", "sl": sl})


@csrf_protect
@require_POST
def hod_reject(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")
    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    remark = data.get("remark", "")
    if not sl:
        return _bad_request("Missing sl")
    if not remark:
        return _bad_request("Rejection remark required")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hod_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        # ❌ Do not overwrite HOD name
        obj.hod_approval = "Rejected"
        obj.hod_remark = remark[:50]
        obj.hod_approvedot = "0"
        obj.hodapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({"status": "success", "message": "Rejected", "sl": sl})


@csrf_protect
@require_POST
def hod_correct(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")
    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    minutes = data.get("minutes")
    remark = data.get("remark", "Corrected by HOD")

    try:
        minutes_int = int(minutes)
    except (TypeError, ValueError):
        return _bad_request("Enter valid minutes")

    if minutes_int <= 0:
        return _bad_request("Minutes must be > 0")
    if not sl:
        return _bad_request("Missing sl")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hod_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        # ❌ Do not overwrite obj.hod
        obj.hod_approval = "Approved"
        obj.hod_remark = remark[:50]
        obj.hod_approvedot = str(minutes_int)
        obj.hodapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({
        "status": "success",
        "message": "Correction saved",
        "sl": sl,
        "approved_minutes": minutes_int
    })




# ==========================================
# HR VIEW — ONLY WORKING STAFF
# ==========================================

def hr(request):
    if not request.session.get("is_logged_in"):
        return redirect("index")

    if not request.session.get("is_hr"):
        return render(request, "hr.html", {"staff": [], "active_tab": "hr"})

    # ---------------------------------------------------------
    # Only show HOD approved & not yet HR processed
    # ---------------------------------------------------------
    ot_qs = (
        Otdetails.objects.using("mssql")
        .annotate(otdate_only=Cast("otdate", output_field=DateField()))
        .filter(hod_approval="Approved")
        .exclude(hr_approval__in=["Approved", "Rejected"])
    )

    ot_rows = list(ot_qs.values())

    staff_codes = [r["empid"] for r in ot_rows if r.get("empid")]

    # ---------------------------------------------------------
    # Staff Map
    # ---------------------------------------------------------
    staff_map = {
        str(s.code): {
            "name": s.name or "",
            "cat": s.cat or "",
            "wunit": s.wunit or ""
        }
        for s in Staffodtls.objects.using("mssql")
        .filter(code__in=staff_codes, status__iexact="WORKING")
    }

    # ---------------------------------------------------------
    # ✅ IMAGE FIX (Dynamic Host)
    # ---------------------------------------------------------
    scheme = "https" if request.is_secure() else "http"
    host = request.get_host()

    if settings.DEBUG:
        base_url = f"{scheme}://{host}/images/"
    else:
        base_url = f"{scheme}://{host}/all_image/"

    photo_map = {}

    for s in Staffdtls.objects.using("mssql").filter(code__in=staff_codes).values("code", "photo"):
        raw = s.get("photo") or ""
        if raw:
            filename = os.path.basename(str(raw).replace("\\", "/"))
            if filename:
                photo_map[str(s["code"])] = urljoin(base_url, filename)

    # ---------------------------------------------------------
    # Build Final Items
    # ---------------------------------------------------------
    items = []

    for r in ot_rows:
        empid = str(r["empid"]).strip()
        sdata = staff_map.get(empid)

        if not sdata:
            continue

        ot_time = r.get("ot_time") or ""
        ftime, ttime = ot_time.split(" to ") if " to " in ot_time else ("", "")

        approved_min = r.get("hod_approvedot") if r.get("hod_approvedot") else r.get("otmin")

        items.append({
            "sl": r["sl"],
            "code": empid,
            "name": sdata["name"],
            "dept": sdata["wunit"],
            "cat": sdata["cat"],
            "purpose": r["purpose"],
            "date": r["otdate"].strftime("%d-%m-%Y") if r["otdate"] else "",
            "fromtime": ftime,
            "totime": ttime,
            "otmin": int(approved_min or 0),
            "photo": photo_map.get(empid, "/static/images/user.png"),
            "approval_source": "Pending HR Action",
        })

    return render(request, "hr.html", {
        "staff": items,
        "active_tab": "hr"
    })

@csrf_protect
@require_POST
def hr_approve(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")

    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    remark = data.get("remark", "")
    if not sl:
        return _bad_request("Missing sl")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hr_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        obj.hr_approval = "Approved"
        obj.hr_remark = remark[:50] if remark else None
        obj.hr_approvedot = obj.hod_approvedot or str(obj.otmin)
        obj.hrapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({"status": "success", "message": "HR Approved", "sl": sl})


@csrf_protect
@require_POST
def hr_reject(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")

    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    remark = data.get("remark", "")
    if not sl:
        return _bad_request("Missing sl")
    if not remark:
        return _bad_request("Rejection remark required")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hr_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        obj.hr_approval = "Rejected"
        obj.hr_remark = remark[:50]
        obj.hr_approvedot = "0"
        obj.hrapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({"status": "success", "message": "HR Rejected", "sl": sl})


@csrf_protect
@require_POST
def hr_correct(request):
    if not _is_ajax(request):
        return HttpResponseBadRequest("Invalid request")

    data = _json_body(request)
    if not data:
        return _bad_request("Invalid JSON")

    sl = data.get("sl")
    minutes = data.get("minutes")
    remark = data.get("remark", "HR Correction")

    try:
        minutes_int = int(minutes)
    except (TypeError, ValueError):
        return _bad_request("Enter valid minutes")

    if minutes_int <= 0:
        return _bad_request("Minutes must be > 0")
    if not sl:
        return _bad_request("Missing sl")

    with transaction.atomic(using="mssql"):
        obj = get_object_or_404(Otdetails.objects.using("mssql"), sl=sl)
        if obj.hr_approval in ["Approved", "Rejected"]:
            return _bad_request("Already actioned")

        obj.hr_approval = "Approved"
        obj.hr_remark = remark[:50]
        obj.hr_approvedot = str(minutes_int)
        obj.hrapprovaldate = timezone.now()
        obj.save(using="mssql")

    return JsonResponse({
        "status": "success",
        "message": "Correction saved",
        "sl": sl,
        "approved_minutes": minutes_int
    })


# ==========================================
# STATUS PAGE — ONLY WORKING STAFF
# ==========================================

def stat(request, emp_code=None):
    if not request.session.get("is_logged_in"):
        return redirect("index")

    emp_code = request.session.get("emp_code")
    staff = Staffodtls.objects.using("mssql").filter(code=emp_code, status__iexact="WORKING").first()
    if not staff:
        return render(request, "status.html", {"records": [], "note": "Inactive staff."})

    today = datetime.now().date()
    start_date = today - timedelta(days=30)
    end_date = today

    records = (
        Otdetails.objects.using("mssql")
        .filter(empid=str(emp_code), otdate__date__range=(start_date, end_date))
        .order_by("-otdate")
    )

    for r in records:
        hr_approval = (r.hr_approval or "").lower()
        hod_approval = (r.hod_approval or "").lower()
        if hr_approval == "approved":
            r.status, r.status_color, r.reason = "Approved", "text-green-500", r.hr_remark or "Approved by HR"
        elif hod_approval == "rejected" or hr_approval == "rejected":
            r.status, r.status_color, r.reason = "Rejected", "text-red-500", r.hr_remark or r.hod_remark or "Rejected"
        else:
            r.status, r.status_color, r.reason = "Pending", "text-yellow-500", "Awaiting approval"

    return render(request, "status.html", {
        "records": records,
        "start_date": start_date,
        "end_date": end_date,
        "emp_code": emp_code,
    })