import { useEffect, useState } from "react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { api, json } from "../services/ragService";

const box = "rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 p-5 mb-6";
const input = "border border-slate-300 rounded p-1 w-full min-w-16 bg-transparent";
const button = "rounded-lg bg-blue-700 text-white px-4 py-2 mr-2 disabled:opacity-50";

function Editor({ report, onSave }) {
  const [rows, setRows] = useState(report.parameters);
  const [date, setDate] = useState(report.report_date || "");
  const edit = (i, key, v) => setRows(rows.map((r, n) => (n === i ? { ...r, [key]: v } : r)));
  const number = (v) => (v === "" || v == null ? null : Number(v));
  const save = () => onSave({
    report_date: date,
    parameters: rows.map((r) => ({ ...r, value: number(r.value), low: number(r.low), high: number(r.high) })),
  });
  return (
    <div className="overflow-x-auto">
      <p className="my-2 text-sm">Check every row against your original report, fix mistakes, then confirm. Highlighted rows were hard to read.</p>
      <label>Report date <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="border rounded p-1" /></label>
      <table className="w-full text-sm mt-2">
        <thead><tr>{["Test", "Value", "Unit", "Low", "High", "Status", ""].map((h) => <th key={h} className="text-left">{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className={r.confidence != null && r.confidence < 0.8 ? "bg-amber-100 dark:bg-amber-900" : ""}>
              {["test_name", "value", "unit", "low", "high"].map((k) => (
                <td key={k}><input aria-label={k} value={r[k] ?? ""} onChange={(e) => edit(i, k, e.target.value)} className={input} /></td>
              ))}
              <td>{report.verified ? r.status : "Unverified"}</td>
              <td><button onClick={() => setRows(rows.filter((_, n) => n !== i))}>Remove</button></td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="underline mr-4 my-3" onClick={() => setRows([...rows, { test_name: "", value: "", unit: "" }])}>Add row</button>
      <button className={button} disabled={!date || !rows.length} onClick={save}>Confirm values</button>
    </div>
  );
}

function download(report) {
  const lines = report.parameters.map((p) => `${p.test_name}: ${p.value} ${p.unit} (range ${p.low ?? "-"} to ${p.high ?? "-"}) - ${p.status}`);
  const text = [`MediLens AI summary, ${report.report_date}`, ...lines, "Not a medical diagnosis."].join("\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
  link.download = `summary-${report.report_date}.txt`;
  link.click();
  URL.revokeObjectURL(link.href);
}

export default function Reports({ token, selected, onSelect, onStats }) {
  const [reports, setReports] = useState([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [test, setTest] = useState("");
  const [series, setSeries] = useState({});

  useEffect(() => {
    api("/reports/compare", token).then(setSeries).catch(() => {});
    const done = reports.filter((r) => r.verified).length;
    onStats([reports.length, done, reports.length - done]);
  }, [token, reports, onStats]);

  useEffect(() => {
    api("/reports", token).then(setReports).catch((e) => setMessage(e.message));
  }, [token]);

  async function run(action) {
    setBusy(true);
    setMessage("");
    try {
      await action();
      setReports(await api("/reports", token));
    } catch (e) {
      setMessage(e.message);
    }
    setBusy(false);
  }

  const upload = (file) => run(async () => {
    const body = new FormData();
    body.append("file", file);
    const report = await api("/reports", token, { method: "POST", body });
    onSelect(report.id);
  });

  const names = Object.keys(series);
  const chosen = series[test] ? test : names[0];
  const points = series[chosen] || [];
  const current = reports.find((r) => r.id === selected);

  return (
    <>
      <section className={box}>
        <h2 className="text-xl font-bold">Upload a report</h2>
        <p className="text-sm">PDF, JPG or PNG, up to 10 MB. Your file is read, and only the extracted values are saved.</p>
        <input type="file" accept=".pdf,.jpg,.jpeg,.png" disabled={busy} className="mt-3"
          onChange={(e) => { if (e.target.files[0]) upload(e.target.files[0]); e.target.value = ""; }} />
        {busy && <p>Working...</p>}
        {message && <p role="alert" className="text-red-600">{message}</p>}
      </section>

      <section className={box}>
        <h2 className="text-xl font-bold">My reports ({reports.length})</h2>
        {reports.map((r) => (
          <div key={r.id} className="flex flex-wrap gap-3 py-2">
            <button className="underline" onClick={() => onSelect(r.id)}>{r.filename}</button>
            <span>{r.verified ? `Verified, ${r.report_date}` : "Needs verification"}</span>
            {r.verified && <button onClick={() => download(r)}>Download summary</button>}
            <button className="text-red-600" onClick={() => window.confirm("Delete this report?") &&
              run(async () => { await api(`/reports/${r.id}`, token, { method: "DELETE" }); onSelect(null); })}>Delete</button>
          </div>
        ))}
        {current && <Editor key={`${current.id}-${current.verified}`} report={current}
          onSave={(body) => run(() => api(`/reports/${current.id}`, token, json("PUT", body)))} />}
      </section>

      <section id="compare" className={box}>
        <h2 className="text-xl font-bold">Compare over time</h2>
        {!chosen ? <p>Confirm at least one report to see trends.</p> : (
          <>
            <select value={chosen} onChange={(e) => setTest(e.target.value)} className="border rounded p-2 my-2 bg-white text-black">
              {names.map((n) => <option key={n}>{n}</option>)}
            </select>
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={points}><XAxis dataKey="date" /><YAxis /><Tooltip /><Line dataKey="value" stroke="#2563eb" /></LineChart>
            </ResponsiveContainer>
          </>
        )}
      </section>
    </>
  );
}
