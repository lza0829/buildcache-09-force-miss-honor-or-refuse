from __future__ import annotations
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator
from app.services import build as S

router = APIRouter()


class ChangeIn(BaseModel):
    工程ID: int = 1
    路径: str
    摘要: str


class HitIn(BaseModel):
    工程ID: int = 1
    键摘要: str
    强制未命中: bool = False

    @field_validator("强制未命中", mode="before")
    @classmethod
    def _parse_force_miss(cls, v):
        # 接口主参数名就是「强制未命中」；兼容页面/脚本传来的中文是/否与字符串布尔。
        if isinstance(v, str):
            return v.strip() in ("是", "true", "True", "TRUE", "1", "yes", "Yes", "on")
        return bool(v)


class InvalidateIn(BaseModel):
    工程ID: int = 1
    条目ID: int | None = None
    键摘要: str | None = None


class PolicyIn(BaseModel):
    上限条数: int | None = None
    TTL分钟: int | None = None
    自动作废: str | None = None
    冻结: str | None = None
    # 策钉页新放的「强未命中听法」：canonical 名 + 若干兼容别名
    强未命中听法: str | None = None
    强未命中处置: str | None = None
    强制未命中听法: str | None = None
    force_mode: str | None = None


class HalfStartIn(BaseModel):
    工程ID: int = 1
    目标键: str


class HalfFinishIn(BaseModel):
    半编ID: int
    成功: bool = True


class VerifyIn(BaseModel):
    工程ID: int = 1
    投影: str


class FpIn(BaseModel):
    工程ID: int = 1
    指纹: str


@router.get("/总览")
def overview(工程ID: int = 1):
    return S.overview(工程ID)


@router.get("/工程册")
def projects():
    return {"列表": S.list_projects()}


@router.get("/模块")
def modules(工程ID: int = 1):
    return {"列表": S.list_modules(工程ID)}


@router.get("/变更加")
def changes(工程ID: int = 1):
    return {"列表": S.list_changes(工程ID)}


@router.post("/变更加")
def add_change(body: ChangeIn):
    return S.add_change(body.工程ID, body.路径, body.摘要)


@router.get("/编译队")
def jobs(工程ID: int = 1):
    return {"列表": S.list_jobs(工程ID)}


@router.get("/缓存格")
def cache(工程ID: int = 1):
    return {"列表": S.list_cache(工程ID)}


@router.get("/产物纹")
def arts(工程ID: int = 1):
    return {"列表": S.list_artifacts(工程ID)}


@router.get("/策钉页")
def policy_get():
    return S.get_policy()


@router.post("/策钉页")
def policy_set(body: PolicyIn):
    mode_raw = (
        body.强未命中听法
        or body.强未命中处置
        or body.强制未命中听法
        or body.force_mode
    )
    if mode_raw is not None and S.normalize_force_mode(mode_raw) is None:
        raise HTTPException(
            status_code=400,
            detail=f"未知强未命中听法档位：{mode_raw}（仅支持「贯彻重落」或「拒绝强制」）",
        )
    try:
        return S.set_policy(
            max_entries=body.上限条数,
            ttl_min=body.TTL分钟,
            auto_invalidate=body.自动作废,
            freeze=body.冻结,
            force_mode=mode_raw,
        )  # keys map inside service
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/命中判")
def hit(body: HitIn):
    return S.decide_hit(body.工程ID, body.键摘要, body.强制未命中)


@router.post("/作废手")
def inv(body: InvalidateIn):
    return S.invalidate(body.工程ID, body.条目ID, body.键摘要)


@router.get("/半编途")
def half_list(工程ID: int = 1):
    return {"列表": S.list_inflight(工程ID)}


@router.post("/半编途/起")
def half_start(body: HalfStartIn):
    return S.start_half(body.工程ID, body.目标键)


@router.post("/半编途/收")
def half_finish(body: HalfFinishIn):
    return S.finish_half(body.半编ID, body.成功)


@router.get("/台账读")
def events(工程ID: int = 1):
    return {"列表": S.list_events(工程ID)}


@router.get("/对照屏")
def verify(工程ID: int = 1):
    return S.get_verify(工程ID)


@router.post("/对照屏")
def verify_set(body: VerifyIn):
    return S.set_verify(body.工程ID, body.投影)


@router.post("/指纹核")
def fp(body: FpIn):
    return S.fingerprint_check(body.工程ID, body.指纹)
