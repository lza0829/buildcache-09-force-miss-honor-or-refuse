import React, { useEffect, useState } from "react";
import { api } from "../api";

const PROJECTS = [
  { id: 1, name: "构工甲" },
  { id: 2, name: "构工乙" },
];

export default function Arts() {
  const [pid, setPid] = useState(1);
  const [list, setList] = useState([]);
  const load = async (id = pid) => setList((await api.arts(id)).列表 || []);
  useEffect(() => { load(pid); }, [pid]);
  return (
    <div>
      <h1>产物纹</h1>
      <p className="lead">编译产物名称与指纹；贯彻重落会在此新增一行换指纹的产物，拒绝强制不产生新纹。</p>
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
          <thead><tr><th>ID</th><th>名称</th><th>指纹</th><th>KB</th><th>任务</th><th>时间</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.name}</td><td>{x.fingerprint}</td><td>{x.size_kb}</td><td>{x.job_id || "-"}</td><td>{x.at}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
