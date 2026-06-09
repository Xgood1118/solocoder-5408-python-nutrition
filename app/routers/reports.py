from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.models.report import CustomerWeeklyReport, NutritionistWeeklyReport, CompanyWeeklyReport
from app.models.customer import User
from app.models.enums import UserRole
from app.services.report_service import report_service
from app.services.customer_service import customer_service
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/reports", tags=["统计报表"])


@router.get("/weekly/customer/{customer_id}", response_model=CustomerWeeklyReport)
def get_customer_weekly_report(
    customer_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.CUSTOMER and customer_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他客户数据")

    if current_user.role == UserRole.NUTRITIONIST:
        profile = customer_service.get_profile_by_customer_id(customer_id)
        if profile and profile.nutritionist_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权访问该客户数据")

    return report_service.generate_customer_weekly_report(customer_id)


@router.get("/weekly/nutritionist/{nutritionist_id}", response_model=NutritionistWeeklyReport)
def get_nutritionist_weekly_report(
    nutritionist_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.NUTRITIONIST and nutritionist_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他营养师数据")
    if current_user.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="权限不足")

    return report_service.generate_nutritionist_weekly_report(nutritionist_id)


@router.get("/weekly/company", response_model=CompanyWeeklyReport)
def get_company_weekly_report(
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    return report_service.generate_company_weekly_report()


@router.get("/weekly/nutritionist/{nutritionist_id}/pdf")
def export_nutritionist_weekly_pdf(
    nutritionist_id: str,
    current_user: User = Depends(auth_service.get_current_user),
):
    if current_user.role == UserRole.NUTRITIONIST and nutritionist_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问其他营养师数据")
    if current_user.role == UserRole.CUSTOMER:
        raise HTTPException(status_code=403, detail="权限不足")

    report = report_service.generate_nutritionist_weekly_report(nutritionist_id)
    return report_service.export_report_pdf(report, "nutritionist")


@router.get("/weekly/company/excel")
def export_company_weekly_excel(
    current_user: User = Depends(auth_service.require_roles([UserRole.ADMIN])),
):
    report = report_service.generate_company_weekly_report()
    return report_service.export_report_excel(report, "company")
