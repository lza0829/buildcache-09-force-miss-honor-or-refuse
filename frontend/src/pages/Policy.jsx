import React, { useEffect, useState } from "react";
import { api } from "../api";

const MODE_RELAND = "贯彻重落";
const MODE_REJECT = "拒绝强制";

export default function Policy() {
  const [p, setP] = useState(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const load = async () => setP(await api.policy());
  useEffect(() => { load().catch((e) => setErr(String(e.message || e))); }, []);
  const save = async () => {
    setErr("");
    try {
      const r = await api.setPolicy({
        上限条数: +p.max_entries,
        TTL分钟: +p.ttl_min,
        自动作废: p.auto_invalidate,
        冻结: p.freeze,
        强未命中听法: p.force_mode || p["强未命中听法"] || MODE_RELAND,
      });
      setP(r);
      setMsg(JSON.stringify(r, null, 2));
    } catch (e) {
      setErr(String(e.message || e));
    }
  };
  if (!p) return <div>加载中…</div>;
  const mode = p.force_mode || p["强未命中听法"] || MODE_RELAND;
  return (
    <div>
      <h1>策钉页</h1>
      <p className="lead">缓存上限、TTL、自动作废、冻结，以及健康格被强制未命中时的处置听法。</p>
      <div className="panel">
        <div className="row">
          <label>上限条数<input type="number" value={p.max_entries} onChange={(e) => setP({ ...p, max_entries: e.target.value })} /></label>
          <label>TTL分钟<input type="number" value={p.ttl_min} onChange={(e) => setP({ ...p, ttl_min: e.target.value })} /></label>
          <label>自动作废
            <select value={p.auto_invalidate} onChange={(e) => setP({ ...p, auto_invalidate: e.target.value })}>
              <option>是</option><option>否</option>
            </select>
          </label>
          <label>冻结
            <select value={p.freeze} onChange={(e) => setP({ ...p, freeze: e.target.value })}>
              <option>否</option><option>是</option>
            </select>
          </label>
        </div>
      </div>
      <div className="panel force-mode-panel">
        <div className="force-mode-title">强未命中听法（健康格当面被强制时只听这一枚处置）</div>
        <div className="row">
          <label className="force-mode-label">强未命中听法
            <select
              data-testid="force-mode"
              value={mode}
              onChange={(e) => setP({ ...p, force_mode: e.target.value, 强未命中听法: e.target.value })}
            >
              <option value={MODE_RELAND}>{MODE_RELAND}</option>
              <option value={MODE_REJECT}>{MODE_REJECT}</option>
            </select>
          </label>
          <button onClick={save}>保存策钉</button>
        </div>
        <p className="force-mode-hint">
          {mode === MODE_REJECT
            ? "当前档位：拒绝强制。健康有效格被带上强制未命中时，本笔明确拒绝，成员、击次与指纹三列保持强制前抄录；关掉强制后的普裁仍命中原格。"
            : "当前档位：贯彻重落。健康有效格被带上强制未命中时，本笔不返回命中，照未命中路径重新落格，旧格不以本笔加击次，新格指纹/占用至少一处可核变化，编译队留有未命中行。"}
        </p>
        <p className="force-mode-hint">
          命中判页上的「强制未命中」勾选只负责把强制标记送上接口，顶替不了这枚听法；
          本来就不存在的键（如 ghost-miss）在两档下都照常走未命中落格。冻结保持「否」，本单不走冻结窗。
        </p>
      </div>
      {err && <div className="msg msg-error">{err}</div>}
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
