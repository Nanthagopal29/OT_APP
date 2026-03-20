from django.contrib import admin
from .models import Otdetails


class OtdetailsAdmin(admin.ModelAdmin):
    list_display = ('empid', 'empname', 'otdate', 'otmin', 'ot_time', 'hod', 'hod_approval', 'hr_approval', 'hod_remark', 'hr_remark', 'hod_approvedot', 'hr_approvedot', 'applieddate', 'hodapprovaldate', 'hrapprovaldate')



admin.site.register(Otdetails, OtdetailsAdmin)





