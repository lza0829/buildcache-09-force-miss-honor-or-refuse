import React, { useEffect, useState } from "react";
import { api } from "../api";

const PROJECTS = [
  { id: 1, name: "构工甲" },
  { id: 2, name: "构工乙" },
];

export default function Cache() {
  const [pid, setPid] = useState(1);
  const [list, setList] = useState([]);
  const [err, setErr] = useState("");
  const load = async (id = pid) => {
    setErr("");
    try {
      setList((await api.cache(id)).列表 || []);
    } catch (e) {
      setErr(String(e.message || e));
    }
  };
  useEffect(() => { load(pid); }, [pid]);
  return (
    <div>
      <h1>缓存格</h1>
      <p className="lead">有效 / 作废 / 驱逐条目与占用；甲、乙工程口袋隔离，切换工程旁读。</p>
      <div className="row">
        <label>工程
          <select value={pid} onChange={(e) => setPid(+e.target.value)} data-testid="cache-project">
            {PROJECTS.map((p) => <option key={p.id} value={p.id}>{p.id} · {p.name}</option>)}
          </select>
        </label>
        <button className="secondary" onClick={() => load()}>刷新</button>
      </div>
      {err && <div className="msg msg-error">{err}</div>}
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>键摘要</th><th>产物指纹</th><th>KB</th><th>命中次数</th><th>态</th><th>落格时间</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id} className={x.key_digest === "dig-core-01" ? "row-focus" : ""}><td>{x.id}</td><td>{x.key_digest}</td><td>{x.artifact_fp}</td><td>{x.size_kb}</td><td data-testid={`hits-${x.id}`}>{x.hits}</td><td>{x.state}</td><td>{x.at}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
