from django.db import models
from django.utils import timezone
from datetime import timedelta

class Otstaff(models.Model):
    code = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=70)
    wunit = models.CharField(max_length=70, blank=True, null=True)
    cat = models.CharField(max_length=70, blank=True, null=True)
    photo = models.CharField(db_column='Photo', max_length=8000, blank=True, null=True)  # Field name made lowercase.
    otmin = models.IntegerField(db_column='OtMin', blank=True, null=True)  # Field name made lowercase.
    date = models.CharField(db_column='Date', max_length=4000, blank=True, null=True)  # Field name made lowercase.
    row = models.BigIntegerField(db_column='Row', blank=True, null=True)  # Field name made lowercase.
    hod = models.IntegerField(blank=True, null=True)
    fromtime = models.CharField(db_column='FromTime', max_length=4000, blank=True, null=True)  # Field name made lowercase.
    totime = models.CharField(db_column='ToTime', max_length=4000, blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'OTStaff'



class Employeelogin(models.Model):
    code = models.IntegerField(db_column='Code', primary_key=True,unique=True)  # Field name made lowercase.
    name = models.CharField(db_column='Name', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    email = models.CharField(db_column='Email', unique=True, max_length=100, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    ot = models.BooleanField(db_column='OT')  # Field name made lowercase.
    password = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'EmployeeLogin'


class PasswordOTP(models.Model):
    code = models.IntegerField()                 # Employeelogin.code
    email = models.EmailField()
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_used = models.BooleanField(default=False)

    @classmethod
    def create_for(cls, code, email, ttl_minutes=5):
        from random import randint
        otp = f"{randint(0, 999999):06d}"
        return cls.objects.create(
            code=code,
            email=email,
            otp=otp,
            expires_at=timezone.now() + timedelta(minutes=ttl_minutes),
        )


class Otdetails(models.Model):
    sl = models.AutoField(primary_key=True)
    empid = models.CharField(db_column='EmpID', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    empname = models.CharField(db_column='EmpName', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    dept = models.CharField(db_column='Dept', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    purpose = models.CharField(db_column='Purpose', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    otdate = models.DateTimeField(db_column='OtDate')  # Field name made lowercase.
    otmin = models.CharField(db_column='Otmin', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS')  # Field name made lowercase.
    hod = models.CharField(db_column='HOD', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hod_approval = models.CharField(db_column='Hod_Approval', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hr_approval = models.CharField(db_column='Hr_Approval', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hod_remark = models.CharField(db_column='Hod_Remark', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hr_remark = models.CharField(db_column='Hr_Remark', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hod_approvedot = models.CharField(db_column='Hod_ApprovedOT', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    hr_approvedot = models.CharField(db_column='Hr_ApprovedOT', max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    ot_time = models.CharField(db_column='OT_Time', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    applieddate = models.DateTimeField(db_column='AppliedDate', blank=True, null=True)  # Field name made lowercase.
    hodapprovaldate = models.DateTimeField(db_column='HodApprovalDate', blank=True, null=True)  # Field name made lowercase.
    hrapprovaldate = models.DateTimeField(db_column='HrApprovalDate', blank=True, null=True)  # Field name made lowercase.

    class Meta:
        managed = False
        db_table = 'Trs_OtDetails'


class Staffodtls(models.Model):
    code = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=70, db_collation='SQL_Latin1_General_CP1_CI_AS')
    wunit = models.CharField(max_length=70, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    cat = models.CharField(max_length=70, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    hod = models.IntegerField(blank=True, null=True)
    status = models.CharField(max_length=20, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
   

    class Meta:
        managed = False
        db_table = 'Staffodtls'



class Staffdtls(models.Model):
    code = models.IntegerField()
    name = models.CharField(max_length=70, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    salary = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    wrkhrs = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    sl = models.IntegerField(blank=True, null=True)
    cat = models.CharField(max_length=10, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    sun = models.CharField(max_length=3, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    daily = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    wrk_cat = models.CharField(max_length=25, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    night_tiffin = models.DecimalField(max_digits=18, decimal_places=2, blank=True, null=True)
    mobile = models.CharField(max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    intercom = models.CharField(db_column='INTERCOM', max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)  # Field name made lowercase.
    bank = models.CharField(max_length=200, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    ipayamt = models.DecimalField(db_column='Ipayamt', max_digits=18, decimal_places=2, blank=True, null=True)  # Field name made lowercase.
    sex = models.CharField(max_length=1, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    createddt = models.DateTimeField(blank=True, null=True)
    modifydt = models.DateTimeField(blank=True, null=True)
    nattgrp = models.CharField(max_length=20, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    inspection = models.CharField(max_length=3, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    url = models.CharField(max_length=800, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    aempwatch = models.CharField(max_length=3, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    photo = models.CharField(max_length=400, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    allowin = models.CharField(max_length=5, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    dob = models.DateTimeField(db_column='DOB', blank=True, null=True)  # Field name made lowercase.
    doj = models.DateTimeField(blank=True, null=True)
    dor = models.DateTimeField(db_column='DOR', blank=True, null=True)  # Field name made lowercase.
    basic_da = models.DecimalField(db_column='Basic_da', max_digits=18, decimal_places=2, blank=True, null=True)  # Field name made lowercase.
    hra = models.DecimalField(db_column='Hra', max_digits=18, decimal_places=2, blank=True, null=True)  # Field name made lowercase.
    otha = models.DecimalField(db_column='OthA', max_digits=18, decimal_places=2, blank=True, null=True)  # Field name made lowercase.
    spla = models.DecimalField(db_column='SplA', max_digits=18, decimal_places=2, blank=True, null=True)  # Field name made lowercase.
    reasonleav = models.CharField(max_length=30, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    rg = models.CharField(max_length=25, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    ce = models.CharField(max_length=3, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    dcalc = models.CharField(max_length=20, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    fsyn = models.CharField(max_length=3, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)
    vercol = models.TextField(db_column='VerCol')  # Field name made lowercase. This field type is a guess.
    id = models.AutoField(primary_key=True)
    aliasname = models.CharField(max_length=50, db_collation='SQL_Latin1_General_CP1_CI_AS', blank=True, null=True)

    class Meta:
        managed = False
        db_table = 'Staffdtls'
