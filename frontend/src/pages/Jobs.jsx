import React, { useEffect, useState } from "react";
import { api } from "../api";

const PROJECTS = [
  { id: 1, name: "构工甲" },
  { id: 2, name: "构工乙" },
];

export default function Jobs() {
  const [pid, setPid] = useState(1);
  const [list, setList] = useState([]);
  const load = async (id = pid) => setList((await api.jobs(id)).列表 || []);
  useEffect(() => { load(pid); }, [pid]);
  return (
    <div>
      <h1>编译队</h1>
      <p className="lead">命中判与半编收口产生的任务行；强制当拍的未命中落格或拒绝迹都在这里留痕。</p>
      <div className="row">
        <label>工程
          <select value={pid} onChange={(e) => setPid(+e.target.value)}>
            {PROJECTS.map((p) => <option key={p.id} value={p.id}>{p.id} · {p.name}</option>)}
          </select>
        </label>
        <button className="secondary" onClick={() => load()}>刷新</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>种类</th><th>态</th><th>缓存命中</th><th>处置备注</th><th>时间</th></tr></thead>
          <tbody>{list.map((x) => (
            <tr key={x.id} className={x.state === "拒绝强制" ? "row-reject" : ""}>
              <td>{x.id}</td><td>{x.kind}</td><td>{x.state}</td><td>{x.cache_hit}</td>
              <td className="note-cell">{x.note || "-"}</td><td>{x.at}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
}
