from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import math
import io

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
import pytz

from app.storage.memory import storage
from app.models.report import (
    CustomerWeeklyReport, NutritionistWeeklyReport, CompanyWeeklyReport,
    DailyNutritionStats
)
from app.models.customer import CustomerProfile
from app.models.enums import CustomerStatus, UserRole, ChronicDisease, MealType
from app.utils.time_utils import get_week_range, utc_to_local_date, local_to_utc
from app.services.customer_service import customer_service
from app.services.meal_service import meal_service
from app.services.food_service import food_service


class ReportService:
    @staticmethod
    def generate_customer_weekly_report(
        customer_id: str,
        reference_date: Optional[datetime] = None,
    ) -> CustomerWeeklyReport:
        profile = customer_service.get_profile_by_customer_id_or_404(customer_id)
        timezone_str = profile.timezone or "Asia/Shanghai"

        week_start_utc, week_end_utc, week_start_str, week_end_str = get_week_range(
            reference_date, timezone_str
        )

        meals = meal_service.list_customer_meals(
            customer_id=customer_id,
            start_date=week_start_str,
            end_date=week_end_str,
            timezone=timezone_str,
        )

        daily_stats_map: Dict[str, DailyNutritionStats] = {}
        local_tz = pytz.timezone(timezone_str)

        for meal in meals:
            local_date = utc_to_local_date(meal.meal_time_utc, timezone_str)
            if local_date not in daily_stats_map:
                daily_stats_map[local_date] = DailyNutritionStats(
                    date=local_date,
                    total_calories=0,
                    target_calories=profile.recommended.daily_calories if profile.recommended else 0,
                    total_protein=0,
                    target_protein=profile.recommended.protein_g if profile.recommended else 0,
                    total_fat=0,
                    target_fat=profile.recommended.fat_g if profile.recommended else 0,
                    total_carbs=0,
                    target_carbs=profile.recommended.carbs_g if profile.recommended else 0,
                    total_sodium=0,
                    total_purine=0,
                    meals_count=0,
                    red_meals_count=0,
                    calories_ratio=0,
                    protein_ratio=0,
                    fat_ratio=0,
                    carbs_ratio=0,
                )

            stats = daily_stats_map[local_date]
            summary = meal.nutrition_summary
            stats.total_calories += summary.total_calories
            stats.total_protein += summary.total_protein
            stats.total_fat += summary.total_fat
            stats.total_carbs += summary.total_carbs
            stats.total_sodium += summary.total_sodium
            stats.total_purine += summary.total_purine
            stats.meals_count += 1

            if meal.feedback and meal.feedback.overall == "red":
                stats.red_meals_count += 1

        daily_stats = sorted(daily_stats_map.values(), key=lambda x: x.date)

        for stats in daily_stats:
            if stats.target_calories > 0:
                stats.calories_ratio = round(stats.total_calories / stats.target_calories, 2)
            if stats.target_protein > 0:
                stats.protein_ratio = round(stats.total_protein / stats.target_protein, 2)
            if stats.target_fat > 0:
                stats.fat_ratio = round(stats.total_fat / stats.target_fat, 2)
            if stats.target_carbs > 0:
                stats.carbs_ratio = round(stats.total_carbs / stats.target_carbs, 2)

        if daily_stats:
            avg_daily_calories = sum(s.total_calories for s in daily_stats) / len(daily_stats)
            avg_protein_ratio = sum(s.protein_ratio for s in daily_stats) / len(daily_stats)
            avg_fat_ratio = sum(s.fat_ratio for s in daily_stats) / len(daily_stats)
            avg_carbs_ratio = sum(s.carbs_ratio for s in daily_stats) / len(daily_stats)
        else:
            avg_daily_calories = 0
            avg_protein_ratio = 0
            avg_fat_ratio = 0
            avg_carbs_ratio = 0

        target_calories = profile.recommended.daily_calories if profile.recommended else 0
        calories_target_rate = round(avg_daily_calories / target_calories, 2) if target_calories > 0 else 0

        meals_per_day = [s.meals_count for s in daily_stats] if daily_stats else [0]
        if len(meals_per_day) > 1:
            mean_meals = sum(meals_per_day) / len(meals_per_day)
            variance = sum((m - mean_meals) ** 2 for m in meals_per_day) / len(meals_per_day)
            std_meals = math.sqrt(variance)
            meal_regularity_score = max(0, 100 - std_meals * 20)
        else:
            meal_regularity_score = 100 if meals_per_day and meals_per_day[0] >= 3 else 50

        red_days_count = sum(1 for s in daily_stats if s.red_meals_count > 0)
        consecutive_red_days = 0
        max_consecutive = 0
        for stats in daily_stats:
            if stats.red_meals_count > 0:
                consecutive_red_days += 1
                max_consecutive = max(max_consecutive, consecutive_red_days)
            else:
                consecutive_red_days = 0
        consecutive_red_days = max_consecutive

        chronic_risks = {}
        if ChronicDisease.DIABETES in profile.chronic_diseases:
            high_gl_meals = sum(
                1 for m in meals
                if m.nutrition_summary.total_gl and m.nutrition_summary.total_gl > 20
            )
            chronic_risks["diabetes"] = {
                "high_gl_meals": high_gl_meals,
                "risk_level": "high" if high_gl_meals > 3 else "medium" if high_gl_meals > 1 else "low"
            }

        if ChronicDisease.HYPERTENSION in profile.chronic_diseases:
            high_sodium_days = sum(1 for s in daily_stats if s.total_sodium > 1500)
            chronic_risks["hypertension"] = {
                "high_sodium_days": high_sodium_days,
                "risk_level": "high" if high_sodium_days > 2 else "medium" if high_sodium_days > 0 else "low"
            }

        if ChronicDisease.GOUT in profile.chronic_diseases:
            high_purine_days = sum(1 for s in daily_stats if s.total_purine > 400)
            chronic_risks["gout"] = {
                "high_purine_days": high_purine_days,
                "risk_level": "high" if high_purine_days > 2 else "medium" if high_purine_days > 0 else "low"
            }

        if consecutive_red_days >= 3:
            overall_feedback = "需要重点关注，连续多日出现红色警告"
        elif calories_target_rate > 1.2 or calories_target_rate < 0.7:
            overall_feedback = "热量摄入偏离目标较大，建议调整饮食结构"
        elif red_days_count > 2:
            overall_feedback = "有改善空间，多日出现红色警告"
        else:
            overall_feedback = "整体表现良好，继续保持"

        customer_name = profile.customer_id
        user = storage.users.get(profile.customer_id)
        if user:
            customer_name = user.real_name or user.username

        return CustomerWeeklyReport(
            customer_id=customer_id,
            customer_name=customer_name,
            week_start=week_start_str,
            week_end=week_end_str,
            avg_daily_calories=round(avg_daily_calories, 1),
            target_calories=target_calories,
            calories_target_rate=round(calories_target_rate, 2),
            avg_protein_ratio=round(avg_protein_ratio, 2),
            protein_target_rate=round(avg_protein_ratio, 2),
            avg_fat_ratio=round(avg_fat_ratio, 2),
            fat_target_rate=round(avg_fat_ratio, 2),
            avg_carbs_ratio=round(avg_carbs_ratio, 2),
            carbs_target_rate=round(avg_carbs_ratio, 2),
            meal_regularity_score=round(meal_regularity_score, 1),
            daily_stats=daily_stats,
            chronic_risks=chronic_risks,
            red_days_count=red_days_count,
            consecutive_red_days=consecutive_red_days,
            overall_feedback=overall_feedback,
        )

    @staticmethod
    def generate_nutritionist_weekly_report(
        nutritionist_id: str,
        reference_date: Optional[datetime] = None,
    ) -> NutritionistWeeklyReport:
        nutritionist = storage.users.get(nutritionist_id)
        if not nutritionist:
            raise HTTPException(status_code=404, detail="营养师不存在")

        profiles = customer_service.list_profiles(
            nutritionist_id=nutritionist_id,
            status=CustomerStatus.ACTIVE,
        )

        customer_reports = []
        for profile in profiles:
            try:
                report = ReportService.generate_customer_weekly_report(
                    profile.customer_id, reference_date
                )
                customer_reports.append(report)
            except Exception:
                pass

        total_customers = len(profiles)
        active_customers = sum(1 for r in customer_reports if r.daily_stats)

        if customer_reports:
            avg_compliance = sum(r.meal_regularity_score for r in customer_reports) / len(customer_reports)
        else:
            avg_compliance = 0

        high_risk_customers = [
            r.customer_id for r in customer_reports
            if r.consecutive_red_days >= 3
        ]

        _, _, week_start_str, week_end_str = get_week_range(reference_date, "Asia/Shanghai")

        return NutritionistWeeklyReport(
            nutritionist_id=nutritionist_id,
            nutritionist_name=nutritionist.real_name or nutritionist.username,
            week_start=week_start_str,
            week_end=week_end_str,
            total_customers_count=total_customers,
            active_customers_count=active_customers,
            avg_compliance_rate=round(avg_compliance, 1),
            high_risk_customers=high_risk_customers,
            customer_reports=customer_reports,
        )

    @staticmethod
    def generate_company_weekly_report(
        reference_date: Optional[datetime] = None,
    ) -> CompanyWeeklyReport:
        profiles = customer_service.list_profiles(status=CustomerStatus.ACTIVE)

        total_employees = len(profiles)
        customer_reports = []
        for profile in profiles:
            try:
                report = ReportService.generate_customer_weekly_report(
                    profile.customer_id, reference_date
                )
                customer_reports.append(report)
            except Exception:
                pass

        active_employees = sum(1 for r in customer_reports if r.daily_stats)

        if customer_reports:
            avg_calories = sum(r.avg_daily_calories for r in customer_reports) / len(customer_reports)
            calories_over_count = sum(1 for r in customer_reports if r.calories_target_rate > 1.1)
            calories_over_rate = calories_over_count / len(customer_reports) if customer_reports else 0
        else:
            avg_calories = 0
            calories_over_rate = 0

        chronic_distribution: Dict[str, int] = {}
        for profile in profiles:
            for disease in profile.chronic_diseases:
                key = disease.value
                chronic_distribution[key] = chronic_distribution.get(key, 0) + 1

        knowledge_scores = {
            "excellent": 0,
            "good": 0,
            "average": 0,
            "poor": 0,
        }

        _, _, week_start_str, week_end_str = get_week_range(reference_date, "Asia/Shanghai")

        return CompanyWeeklyReport(
            week_start=week_start_str,
            week_end=week_end_str,
            total_employees=total_employees,
            active_employees=active_employees,
            avg_calories_intake=round(avg_calories, 1),
            calories_over_rate=round(calories_over_rate, 2),
            avg_protein_ratio=0.2,
            avg_fat_ratio=0.25,
            avg_carbs_ratio=0.55,
            chronic_disease_distribution=chronic_distribution,
            nutrition_knowledge_scores=knowledge_scores,
        )

    @staticmethod
    def export_report_pdf(report, report_type: str = "nutritionist") -> StreamingResponse:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=20,
        )

        if isinstance(report, NutritionistWeeklyReport):
            title = f"营养师周报 - {report.nutritionist_name}"
            story.append(Paragraph(title, title_style))
            story.append(Paragraph(f"统计周期: {report.week_start} 至 {report.week_end}", styles['Normal']))
            story.append(Spacer(1, 0.5 * cm))

            data = [
                ["总客户数", str(report.total_customers_count)],
                ["活跃客户数", str(report.active_customers_count)],
                ["平均达标率", f"{report.avg_compliance_rate}%"],
                ["高风险客户数", str(len(report.high_risk_customers))],
            ]
            t = Table(data, colWidths=[6 * cm, 4 * cm])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('PADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(t)
            story.append(Spacer(1, 1 * cm))

            story.append(Paragraph("客户详情", styles['Heading2']))
            story.append(Spacer(1, 0.3 * cm))

            for cr in report.customer_reports[:10]:
                story.append(Paragraph(f"<b>{cr.customer_name}</b>", styles['Normal']))
                story.append(Paragraph(f"  平均热量: {cr.avg_daily_calories:.0f} kcal (目标: {cr.target_calories:.0f})", styles['Normal']))
                story.append(Paragraph(f"  连续红警天数: {cr.consecutive_red_days} 天", styles['Normal']))
                story.append(Spacer(1, 0.2 * cm))

        doc.build(story)
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=weekly_report.pdf"}
        )

    @staticmethod
    def export_report_excel(report, report_type: str = "company") -> StreamingResponse:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment

        buffer = io.BytesIO()
        wb = Workbook()
        ws = wb.active
        ws.title = "周报数据"

        if isinstance(report, CompanyWeeklyReport):
            headers = ["指标", "数值"]
            data = [
                ["统计周期", f"{report.week_start} 至 {report.week_end}"],
                ["总员工数", report.total_employees],
                ["活跃员工数", report.active_employees],
                ["平均热量摄入", f"{report.avg_calories_intake} kcal"],
                ["热量超标率", f"{report.calories_over_rate * 100}%"],
            ]

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")

            for row, row_data in enumerate(data, 2):
                for col, value in enumerate(row_data, 1):
                    ws.cell(row=row, column=col, value=value)

            ws2 = wb.create_sheet("慢性病分布")
            ws2.cell(row=1, column=1, value="慢性病类型").font = Font(bold=True)
            ws2.cell(row=1, column=2, value="人数").font = Font(bold=True)
            for i, (disease, count) in enumerate(report.chronic_disease_distribution.items(), 2):
                ws2.cell(row=i, column=1, value=disease)
                ws2.cell(row=i, column=2, value=count)

        wb.save(buffer)
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=weekly_report.xlsx"}
        )


report_service = ReportService()
