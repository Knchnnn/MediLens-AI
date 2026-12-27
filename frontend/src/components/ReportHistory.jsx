
import { useEffect, useState } from "react";

import {
  getReportHistory,
  deleteMedicalReport,
} from "../services/reportHistoryService";

function ReportHistory({ token }) {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [expandedReport, setExpandedReport] = useState(null);
  const [deletingReport, setDeletingReport] = useState(null);

  async function loadReports() {
    try {
      setLoading(true);
      setError("");

      const data = await getReportHistory(token);
      setReports(data.reports || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadReports();
  }, [token]);

  async function handleDelete(reportId) {
    const confirmed = window.confirm(
      "Are you sure you want to delete this medical report?"
    );

    if (!confirmed) return;

    try {
      setDeletingReport(reportId);
      setError("");

      await deleteMedicalReport(reportId, token);

      setReports((previousReports) =>
        previousReports.filter((report) => report.id !== reportId)
      );

      if (expandedReport === reportId) {
        setExpandedReport(null);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingReport(null);
    }
  }

  const cardStyle =
    "rounded-lg border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 p-4 transition-colors";

  const headingStyle =
    "font-semibold text-slate-800 dark:text-white";

  const textStyle =
    "text-sm text-slate-600 dark:text-slate-300";

  if (loading) {
    return (
      <p className="mt-8 text-slate-600 dark:text-slate-300">
        Loading your medical reports...
      </p>
    );
  }

  if (error && reports.length === 0) {
    return (
      <p className="mt-8 text-red-500 dark:text-red-400">
        {error}
      </p>
    );
  }

  return (
    <section className="mt-8 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 p-6 shadow transition-colors">

      <h2 className="mb-4 text-xl font-bold text-slate-800 dark:text-white">
        Medical Report History
      </h2>

      {error && (
        <p className="mb-3 rounded-lg bg-red-50 dark:bg-red-950 p-3 text-sm text-red-600 dark:text-red-300">
          {error}
        </p>
      )}

      {reports.length === 0 ? (
        <p className="text-slate-500 dark:text-slate-400">
          You haven't uploaded any medical reports yet.
        </p>
      ) : (
        <div className="space-y-4">

          {reports.map((report) => {
            const isExpanded = expandedReport === report.id;
            const isDeleting = deletingReport === report.id;

            return (
              <div key={report.id} className={cardStyle}>

                <h3 className={headingStyle}>
                  {report.filename}
                </h3>

                <p className={`mt-1 ${textStyle}`}>
                  Report type: {report.report_type || "Unknown"}
                </p>

                <p className={textStyle}>
                  File type: {report.file_type || "Unknown"}
                </p>

                <p className="mt-2 text-xs text-slate-400 dark:text-slate-500">
                  Uploaded:{" "}
                  {report.uploaded_at
                    ? new Date(report.uploaded_at).toLocaleString()
                    : "Unknown"}
                </p>

                {/* Actions */}
                <div className="mt-3 flex flex-wrap gap-2">

                  <button
                    onClick={() =>
                      setExpandedReport(
                        isExpanded ? null : report.id
                      )
                    }
                    className="rounded-lg bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 transition"
                  >
                    {isExpanded ? "Hide Analysis" : "View Analysis"}
                  </button>

                  <button
                    onClick={() => handleDelete(report.id)}
                    disabled={isDeleting}
                    className="rounded-lg bg-red-600 px-4 py-2 text-sm text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-50 transition"
                  >
                    {isDeleting ? "Deleting..." : "Delete"}
                  </button>

                </div>

                {/* Expanded Analysis */}
                {isExpanded && (
                  <div className="mt-4 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 p-4">

                    <h4 className="mb-2 font-semibold text-slate-800 dark:text-white">
                      Saved Report Analysis
                    </h4>

                    <pre className="overflow-x-auto whitespace-pre-wrap break-words text-sm text-slate-700 dark:text-slate-300">
                      {JSON.stringify(report.report_data, null, 2)}
                    </pre>

                  </div>
                )}

              </div>
            );
          })}

        </div>
      )}

    </section>
  );
}

export default ReportHistory;
