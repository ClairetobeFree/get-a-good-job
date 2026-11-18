from typing import Optional

from pydantic import BaseModel, Field, model_validator


class Commute(BaseModel):
    drive_enabled: bool = False
    drive_max_min: Optional[int] = Field(default=None, ge=1, le=300)
    transit_enabled: bool = False
    transit_max_min: Optional[int] = Field(default=None, ge=1, le=300)

    @model_validator(mode="after")
    def _need_minutes(self):
        if self.drive_enabled and not self.drive_max_min:
            raise ValueError("已勾选驾车通勤，请填写分钟数")
        if self.transit_enabled and not self.transit_max_min:
            raise ValueError("已勾选公共交通通勤，请填写分钟数")
        return self


class ProfileIn(BaseModel):
    target_roles: list[str] = Field(min_length=1, description="目标岗位，必填")
    cities: list[str] = Field(min_length=1, description="所在城市，必填")
    home_address: str = ""
    home_location: Optional[dict] = None  # {"lng":..., "lat":...}
    commute: Commute = Commute()
    salary_min: Optional[int] = Field(default=None, ge=0)  # K/月
    salary_max: Optional[int] = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _salary_range(self):
        if self.salary_min and self.salary_max and self.salary_min > self.salary_max:
            raise ValueError("期望薪资下限不能大于上限")
        return self


class ModelIn(BaseModel):
    name: str
    provider: str = "openai"  # openai(兼容协议) | anthropic
    base_url: str
    model: str
    api_key: Optional[str] = None  # 编辑时留空表示不修改


class BatchIn(BaseModel):
    job_ids: list[str]
    force: bool = False
