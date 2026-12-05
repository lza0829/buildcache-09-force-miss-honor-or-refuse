import React, { useEffect, useState } from "react";
import { api } from "../api";

const PROJECTS = [
  { id: 1, name: "构工甲" },
  { id: 2, name: "构工乙" },
];

export default function Ledger() {
  const [pid, setPid] = useState(1);
  const [list, setList] = useState([]);
  const load = async (id = pid) => setList((await api.events(id)).列表 || []);
  useEffect(() => { load(pid); }, [pid]);
  return (
    <div>
      <h1>台账读</h1>
      <p className="lead">变更、命中、作废、策钉与半编事件；强制当拍的重落与拒绝各有专属文案，不共用一句。</p>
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
          <thead><tr><th>ID</th><th>种类</th><th>详情</th><th>时间</th></tr></thead>
          <tbody>{list.map((x) => (
            <tr key={x.id} className={x.detail.includes("【拒绝强制】") ? "row-reject" : x.detail.includes("【贯彻重落】") ? "row-relan" : ""}>
              <td>{x.id}</td><td>{x.kind}</td><td className="detail-cell">{x.detail}</td><td>{x.at}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </div>
  );
}
