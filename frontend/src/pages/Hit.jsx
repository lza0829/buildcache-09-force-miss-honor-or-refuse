import React, { useEffect, useState } from "react";
import { api } from "../api";

const MODE_RELAND = "贯彻重落";
const MODE_REJECT = "拒绝强制";

export default function Hit() {
  const [key, setKey] = useState("dig-core-01");
  const [force, setForce] = useState(false);
  const [policy, setPolicy] = useState(null);
  const [verdict, setVerdict] = useState(null);
  const [err, setErr] = useState("");

  const loadPolicy = async () => {
    try {
      setPolicy(await api.policy());
    } catch {
      /* 策钉读数失败不挡住裁决 */
    }
  };
  useEffect(() => { loadPolicy(); }, []);

  const go = async () => {
    setErr("");
    setVerdict(null);
    try {
      const r = await api.hit({ 工程ID: 1, 键摘要: key, 强制未命中: force });
      setVerdict(r);
      await loadPolicy();
    } catch (e) {
      // 后端若以非 2xx 给出明确拒绝，错误体本身就是处置账，解析出来上屏。
      const text = String(e?.message || e);
      let parsed = null;
      try {
        parsed = JSON.parse(text.slice(text.indexOf("{")));
      } catch {
        parsed = null;
      }
      if (parsed && (parsed.结果 || parsed.detail)) {
        setVerdict(parsed);
      } else {
        setErr(text);
      }
    }
  };

  const mode = policy?.force_mode || policy?.["强未命中听法"] || "";
  const isReject = verdict?.结果 === MODE_REJECT || verdict?.结果 === "拒绝";
  const isReland = verdict?.处置 === MODE_RELAND || verdict?.结果 === "完成" && verdict?.命中 === "否" && verdict?.强制未命中;
  const tone = isReject ? "reject" : isReland ? "reland" : verdict?.命中 === "是" ? "hit" : "miss";

  return (
    <div>
      <h1>命中判</h1>
      <p className="lead">按键摘要裁决命中复用或未命中落格。</p>
      <div className="policy-line">
        策钉页「强未命中听法」当前为：
        <b className={mode === MODE_REJECT ? "tag tag-reject" : "tag tag-relan"}>{mode || "读取中…"}</b>
        <span className="policy-line-note">本页「强制未命中」勾选只上送强制标记，处置档位以策钉页保存值为准。</span>
      </div>
      <div className="row">
        <label>键摘要<input value={key} onChange={(e) => setKey(e.target.value)} /></label>
        <label>强制未命中
          <select value={force ? "是" : "否"} onChange={(e) => setForce(e.target.value === "是")} data-testid="force-toggle">
            <option>否</option><option>是</option>
          </select>
        </label>
        <button onClick={go}>裁决</button>
      </div>
      {err && <div className="msg msg-error">{err}</div>}
      {verdict && (
        <div className={`verdict verdict-${tone}`} data-testid="verdict">
          <div className="verdict-head">
            <span className="verdict-result">{verdict.结果 ?? "完成"}</span>
            <span className="verdict-hit">命中判定：{verdict.命中 ?? "-"}</span>
            {verdict.处置 && <span className="verdict-mode">听法：{verdict.处置}</span>}
            {verdict.任务ID != null && <span className="verdict-job">编译队任务 #{verdict.任务ID}</span>}
          </div>
          <div className="verdict-detail">{verdict.说明 || ""}</div>
          {verdict.原格 && (
            <div className="verdict-cols">
              原格#{verdict.原格.ID}：击次 {verdict.原格.击次} ／ 指纹 {verdict.原格.产物指纹} ／ 占用 {verdict.原格.占用KB}KB ／ 态 {verdict.原格.态}
            </div>
          )}
          {verdict.新格ID && (
            <div className="verdict-cols">
              新落格#{verdict.新格ID}：指纹 {verdict.指纹} ／ 占用 {verdict.占用KB}KB
              {verdict.旧格ID != null && ` ／ 旧格#${verdict.旧格ID} 击次保持 ${verdict.旧击次}`}
            </div>
          )}
          <details className="verdict-raw">
            <summary>接口原始返回</summary>
            <pre>{JSON.stringify(verdict, null, 2)}</pre>
          </details>
        </div>
      )}
    </div>
  );
}
