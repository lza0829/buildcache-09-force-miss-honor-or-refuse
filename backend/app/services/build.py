from __future__ import annotations
from app.db import db
from app.services.common import now, row, rows

# 策钉页「强未命中听法」的两档处置：
#   贯彻重落 —— 健康格被带上强制未命中时，照未命中路径重新落格；
#   拒绝强制 —— 明确拒绝本笔强制，成员/击次/指纹一律不动，随后普裁仍命中原格。
FORCE_RELAND = "贯彻重落"
FORCE_REJECT = "拒绝强制"
FORCE_MODES = (FORCE_RELAND, FORCE_REJECT)

_FORCE_MODE_ALIASES = {
    "贯彻重落": FORCE_RELAND,
    "强制重落": FORCE_RELAND,
    "重落": FORCE_RELAND,
    "honor": FORCE_RELAND,
    "honour": FORCE_RELAND,
    "reland": FORCE_RELAND,
    "rebuild": FORCE_RELAND,
    "enforce": FORCE_RELAND,
    "拒绝强制": FORCE_REJECT,
    "强制拒绝": FORCE_REJECT,
    "拒绝": FORCE_REJECT,
    "refuse": FORCE_REJECT,
    "reject": FORCE_REJECT,
    "deny": FORCE_REJECT,
}


def normalize_force_mode(value) -> str | None:
    """把接口/页面传来的档位写法归一到库内 canonical 文案；无法识别返回 None。"""
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    if s in FORCE_MODES:
        return s
    key = s.lower().replace("_", "").replace("-", "").replace(" ", "")
    if key in _FORCE_MODE_ALIASES:
        return _FORCE_MODE_ALIASES[key]
    # 中文短句兜底：明确出现“拒绝”归拒绝档，出现“重落/贯彻”归重落档。
    if "拒绝" in s:
        return FORCE_REJECT
    if "重落" in s or "贯彻" in s:
        return FORCE_RELAND
    return None


def policy_view(pol: dict) -> dict:
    """策钉行的对外视图：canonical 列 + 任务规格里的中文听法名别名，
    让策钉页、命中判与台账读到的是同一枚处置。"""
    if not pol:
        return {}
    mode = normalize_force_mode(pol.get("force_mode")) or FORCE_RELAND
    out = dict(pol)
    out["force_mode"] = mode
    out["强未命中听法"] = mode
    out["强未命中处置"] = mode
    out["强制未命中听法"] = mode
    out["强制处置"] = mode
    out["force_miss_mode"] = mode
    return out


def overview(project_id: int = 1) -> dict:
    with db() as conn:
        p = row(conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone())
        pol = policy_view(row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone()))
        depth = conn.execute(
            "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["c"]
        size = conn.execute(
            "SELECT COALESCE(SUM(size_kb),0) AS s FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["s"]
        return {"工程": p, "策钉": pol, "有效条数": depth, "占用KB": size}


def list_projects() -> list[dict]:
    with db() as conn:
        return rows(conn.execute("SELECT * FROM projects ORDER BY id").fetchall())


def list_modules(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM modules WHERE project_id=? ORDER BY id", (project_id,)
            ).fetchall()
        )


def list_changes(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM changes WHERE project_id=? ORDER BY id DESC LIMIT 40",
                (project_id,),
            ).fetchall()
        )


def add_change(project_id: int, path: str, digest: str) -> dict:
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO changes(project_id, path, digest, state, at) VALUES (?,?,?,?,?)",
            (project_id, path, digest, "待编", now()),
        )
        cid = cur.lastrowid
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "变更", f"{path}:{digest}", now()),
        )
        return row(conn.execute("SELECT * FROM changes WHERE id=?", (cid,)).fetchone())


def list_jobs(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM jobs WHERE project_id=? ORDER BY id DESC LIMIT 40",
                (project_id,),
            ).fetchall()
        )


def list_cache(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM cache_entries WHERE project_id=? ORDER BY id",
                (project_id,),
            ).fetchall()
        )


def list_artifacts(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM artifacts WHERE project_id=? ORDER BY id DESC LIMIT 40",
                (project_id,),
            ).fetchall()
        )


def get_policy() -> dict:
    with db() as conn:
        return policy_view(row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone()))


def set_policy(**kwargs) -> dict:
    allowed = {"max_entries", "ttl_min", "auto_invalidate", "freeze", "force_mode"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if "force_mode" in fields:
        mode = normalize_force_mode(fields["force_mode"])
        if mode is None:
            raise ValueError(f"未知强未命中听法档位：{fields['force_mode']}")
        fields["force_mode"] = mode
    if not fields:
        return get_policy()
    sets = ", ".join(f"{k}=?" for k in fields)
    with db() as conn:
        conn.execute(f"UPDATE policy SET {sets} WHERE id=1", tuple(fields.values()))
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        view = policy_view(pol)
        detail = (
            "策钉更新："
            f"上限条数={pol['max_entries']}；TTL分钟={pol['ttl_min']}；"
            f"自动作废={pol['auto_invalidate']}；冻结={pol['freeze']}；"
            f"强未命中听法={view['强未命中听法']}"
        )
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (1, '策钉', ?, ?)",
            (detail, now()),
        )
        return view


def decide_hit(project_id: int, key_digest: str, force_miss: bool = False) -> dict:
    """命中判。

    处置只听策钉页的「强未命中听法」（policy.force_mode）：
    - 健康有效格 + 强制未命中 + 拒绝强制档：本笔明确拒绝，
      不插格、不换指纹、不加击次、不产产物，只留拒绝迹；
    - 健康有效格 + 强制未命中 + 贯彻重落档：本笔按未命中重落，
      旧格账不动（不加击次），新落格/新指纹/编译队未命中行齐备；
    - 不带强制：照旧裁决，命中则原格击次 +1，未命中则落格；
    - 本来就不存在的键（如 ghost-miss）：两档都走真未命中落格。
    整笔在单个 SQLite 事务内完成，任何一步失败全部回滚，
    不会留下“成员改了一半、击次改了一半”的半强账。
    """
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        if pol.get("freeze") == "是":
            return {"结果": "冻结拒裁", "命中": "否", "说明": "策钉冻结中"}
        mode = normalize_force_mode(pol.get("force_mode")) or FORCE_RELAND
        ent = row(
            conn.execute(
                "SELECT * FROM cache_entries "
                "WHERE project_id=? AND key_digest=? AND state='有效' ORDER BY id ASC",
                (project_id, key_digest),
            ).fetchone()
        )
        forced_on_healthy = bool(force_miss) and bool(ent)

        # ---- 档一：拒绝强制。本笔失败/明确拒绝，三列保持强制前抄录 ----
        if forced_on_healthy and mode == FORCE_REJECT:
            cur = conn.execute(
                "INSERT INTO jobs(project_id, change_id, kind, state, cache_hit, note, at) "
                "VALUES (?,?,?,?,?,?,?)",
                (
                    project_id,
                    None,
                    "命中判",
                    "拒绝强制",
                    "—",
                    f"强未命中听法=拒绝强制：健康格 {key_digest} 的本笔强制被拒绝，原格不改写",
                    now(),
                ),
            )
            jid = cur.lastrowid
            detail = (
                f"【拒绝强制】强制未命中被策钉听法拒绝：{key_digest} 原格#{ent['id']} "
                f"保持强制前账（击次{ent['hits']}／指纹{ent['artifact_fp']}／"
                f"占用{ent['size_kb']}KB）；未走未命中落格，成员、击次、指纹均未改写"
            )
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
                (project_id, "命中判", detail, now()),
            )
            return {
                "结果": FORCE_REJECT,
                "命中": "拒绝",
                "处置": FORCE_REJECT,
                "强制未命中": True,
                "任务ID": jid,
                "原格": {
                    "ID": ent["id"],
                    "键摘要": key_digest,
                    "态": ent["state"],
                    "击次": ent["hits"],
                    "产物指纹": ent["artifact_fp"],
                    "占用KB": ent["size_kb"],
                },
                "说明": detail,
            }

        # ---- 档二 / 常规：命中复用或未命中落格 ----
        hit = bool(ent) and not force_miss
        forced_reland = forced_on_healthy and mode == FORCE_RELAND
        cur = conn.execute(
            "INSERT INTO jobs(project_id, change_id, kind, state, cache_hit, note, at) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                project_id,
                None,
                "命中判",
                "完成",
                "是" if hit else "否",
                (
                    f"强未命中听法=贯彻重落：健康格 {key_digest} 被强制，按未命中重落"
                    if forced_reland
                    else ""
                ),
                now(),
            ),
        )
        jid = cur.lastrowid
        if hit:
            conn.execute(
                "UPDATE cache_entries SET hits=hits+1 WHERE id=?", (ent["id"],)
            )
            new_hits = int(ent["hits"]) + 1
            detail = (
                f"普裁命中 {key_digest}：原格#{ent['id']} 击次 {ent['hits']}→{new_hits}"
                "（普裁账，不计入任何强制当拍）"
            )
            result = {
                "结果": "完成",
                "命中": "是",
                "任务ID": jid,
                "说明": detail,
            }
        else:
            fp = f"fp-{key_digest[-4:]}-{jid}"
            size = 100 + (jid % 50)
            depth = conn.execute(
                "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
                (project_id,),
            ).fetchone()["c"]
            evicted_id = None
            if depth >= int(pol["max_entries"]):
                oldest = conn.execute(
                    "SELECT id FROM cache_entries WHERE project_id=? AND state='有效' ORDER BY id LIMIT 1",
                    (project_id,),
                ).fetchone()
                if oldest:
                    conn.execute(
                        "UPDATE cache_entries SET state='驱逐' WHERE id=?", (oldest["id"],)
                    )
                    evicted_id = oldest["id"]
            ins = conn.execute(
                "INSERT INTO cache_entries"
                "(project_id, key_digest, artifact_fp, size_kb, hits, state, at) "
                "VALUES (?,?,?,?,0,'有效',?)",
                (project_id, key_digest, fp, size, now()),
            )
            new_id = ins.lastrowid
            conn.execute(
                "INSERT INTO artifacts(project_id, job_id, name, fingerprint, size_kb, at) "
                "VALUES (?,?,?,?,?,?)",
                (project_id, jid, f"out-{jid}.o", fp, size, now()),
            )
            if forced_reland:
                detail = (
                    f"【贯彻重落】强制未命中照未命中重落：{key_digest} 新落格#{new_id} "
                    f"（指纹{fp}／占用{size}KB）；旧格#{ent['id']} 击次保持{ent['hits']}，"
                    f"本笔未给旧格加击次"
                    + (f"；达上限驱逐旧格#{evicted_id}" if evicted_id else "")
                )
                result = {
                    "结果": FORCE_RELAND,
                    "命中": "否",
                    "处置": FORCE_RELAND,
                    "强制未命中": True,
                    "任务ID": jid,
                    "旧格ID": ent["id"],
                    "旧击次": int(ent["hits"]),
                    "新格ID": new_id,
                    "指纹": fp,
                    "占用KB": size,
                    "说明": detail,
                }
            else:
                detail = f"未命中落缓存 {key_digest}：新格#{new_id} 指纹{fp}／占用{size}KB"
                result = {
                    "结果": "完成",
                    "命中": "否",
                    "任务ID": jid,
                    "新格ID": new_id,
                    "指纹": fp,
                    "占用KB": size,
                    "说明": detail,
                }
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "命中判", detail, now()),
        )
        return result


def invalidate(project_id: int, entry_id: int | None = None, key_digest: str | None = None) -> dict:
    with db() as conn:
        if entry_id:
            conn.execute(
                "UPDATE cache_entries SET state='作废' WHERE id=? AND project_id=?",
                (entry_id, project_id),
            )
            target = f"id={entry_id}"
        elif key_digest:
            conn.execute(
                "UPDATE cache_entries SET state='作废' WHERE key_digest=? AND project_id=? AND state='有效'",
                (key_digest, project_id),
            )
            target = key_digest
        else:
            return {"结果": "失败", "说明": "缺目标"}
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (project_id, "作废", target, now()),
        )
        return {"结果": "完成", "目标": target}


def start_half(project_id: int, target: str) -> dict:
    with db() as conn:
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        snap = f"max={pol['max_entries']};ttl={pol['ttl_min']}"
        cur = conn.execute(
            "INSERT INTO inflight(project_id, kind, target, state, policy_snap, at) VALUES (?,?,?,?,?,?)",
            (project_id, "半编", target, "进行中", snap, now()),
        )
        return {"结果": "已起", "半编ID": cur.lastrowid, "策钉快照": snap}


def finish_half(half_id: int, success: bool = True) -> dict:
    with db() as conn:
        h = row(conn.execute("SELECT * FROM inflight WHERE id=?", (half_id,)).fetchone())
        if not h or h["state"] != "进行中":
            return {"结果": "失败", "说明": "无进行中半编"}
        state = "成功" if success else "失败"
        conn.execute("UPDATE inflight SET state=? WHERE id=?", (state, half_id))
        if not success:
            conn.execute(
                "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
                (h["project_id"], "半编失败", h["target"], now()),
            )
            return {"结果": "完成", "半编态": state}
        project_id = h["project_id"]
        target = h["target"]
    decide = decide_hit(project_id, target, force_miss=True)
    return {"结果": "完成", "半编态": state, "收口": decide}


def list_inflight(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM inflight WHERE project_id=? ORDER BY id DESC LIMIT 20",
                (project_id,),
            ).fetchall()
        )


def list_events(project_id: int) -> list[dict]:
    with db() as conn:
        return rows(
            conn.execute(
                "SELECT * FROM events WHERE project_id=? ORDER BY id DESC LIMIT 50",
                (project_id,),
            ).fetchall()
        )


def get_verify(project_id: int) -> dict:
    with db() as conn:
        proj = row(
            conn.execute(
                "SELECT * FROM verify_proj WHERE project_id=? ORDER BY id DESC LIMIT 1",
                (project_id,),
            ).fetchone()
        )
        depth = conn.execute(
            "SELECT COUNT(*) AS c FROM cache_entries WHERE project_id=? AND state='有效'",
            (project_id,),
        ).fetchone()["c"]
        pol = row(conn.execute("SELECT * FROM policy WHERE id=1").fetchone())
        measured = f"有效{depth}条/上限{pol['max_entries']}"
        return {"投影": proj, "实测": measured, "深度": depth, "上限": pol["max_entries"]}


def set_verify(project_id: int, projection: str) -> dict:
    with db() as conn:
        conn.execute(
            "INSERT INTO verify_proj(project_id, kind, projection, at) VALUES (?,?,?,?)",
            (project_id, "缓存深度", projection, now()),
        )
        return get_verify(project_id)


def fingerprint_check(project_id: int, fingerprint: str) -> dict:
    with db() as conn:
        art = row(
            conn.execute(
                "SELECT * FROM artifacts WHERE project_id=? AND fingerprint=?",
                (project_id, fingerprint),
            ).fetchone()
        )
        cache = row(
            conn.execute(
                "SELECT * FROM cache_entries WHERE project_id=? AND artifact_fp=?",
                (project_id, fingerprint),
            ).fetchone()
        )
        ok = bool(art) and bool(cache) and cache.get("state") == "有效"
        return {
            "结果": "一致" if ok else "不一致",
            "产物": art,
            "缓存格": cache,
        }
