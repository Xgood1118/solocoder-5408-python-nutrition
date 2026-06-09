from datetime import datetime, timedelta
from typing import Optional
import pytz


LOCAL_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def local_to_utc(local_time_str: str, timezone_str: str = "Asia/Shanghai") -> datetime:
    local_tz = pytz.timezone(timezone_str)
    local_dt = datetime.strptime(local_time_str, LOCAL_TIME_FORMAT)
    local_dt = local_tz.localize(local_dt)
    utc_dt = local_dt.astimezone(pytz.UTC)
    return utc_dt.replace(tzinfo=None)


def utc_to_local(utc_dt: datetime, timezone_str: str = "Asia/Shanghai") -> str:
    if utc_dt.tzinfo is None:
        utc_dt = pytz.UTC.localize(utc_dt)
    local_tz = pytz.timezone(timezone_str)
    local_dt = utc_dt.astimezone(local_tz)
    return local_dt.strftime(LOCAL_TIME_FORMAT)


def utc_to_local_date(utc_dt: datetime, timezone_str: str = "Asia/Shanghai") -> str:
    if utc_dt.tzinfo is None:
        utc_dt = pytz.UTC.localize(utc_dt)
    local_tz = pytz.timezone(timezone_str)
    local_dt = utc_dt.astimezone(local_tz)
    return local_dt.strftime("%Y-%m-%d")


def get_week_range(reference_date: Optional[datetime] = None, timezone_str: str = "Asia/Shanghai") -> tuple:
    if reference_date is None:
        reference_date = datetime.utcnow()
    local_tz = pytz.timezone(timezone_str)
    local_dt = pytz.UTC.localize(reference_date).astimezone(local_tz) if reference_date.tzinfo is None else reference_date.astimezone(local_tz)
    
    weekday = local_dt.weekday()
    week_start = local_dt - timedelta(days=weekday)
    week_end = week_start + timedelta(days=6)
    
    week_start_utc = local_tz.localize(
        datetime(week_start.year, week_start.month, week_start.day, 0, 0, 0)
    ).astimezone(pytz.UTC).replace(tzinfo=None)
    
    week_end_utc = local_tz.localize(
        datetime(week_end.year, week_end.month, week_end.day, 23, 59, 59)
    ).astimezone(pytz.UTC).replace(tzinfo=None)
    
    return week_start_utc, week_end_utc, week_start.strftime("%Y-%m-%d"), week_end.strftime("%Y-%m-%d")
