
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useEffect, useState } from "react";
import { askMedicalQuestion } from "../services/ragService";

function isTrustedMedicalUrl(value) {
  try {
    const url = new URL(value);

    return (
      url.protocol === "https:" &&
      [
        "medlineplus.gov",
        "www.who.int",
        "www.nhs.uk",
      ].includes(url.hostname)
    );
  } catch {
    return false;
  }
}

function formatMessageTime(timestamp) {
  if (!timestamp) return "";

  const date = new Date(timestamp);

  if (Number.isNaN(date.getTime())) return "";

  return date.toLocaleString();
}

function prepareReportContext(reportContext) {
  if (!reportContext) return null;

  const parameters =
    reportContext.analysis?.parameters || [];

  const ecgMeasurements =
    reportContext.ecg_validation?.measurements || [];

  return {
    file_type: reportContext.file_type || null,

    report_type:
      reportContext.report_classification?.report_type || null,

    report_summary: reportContext.report_summary
      ? {
          summary: reportContext.report_summary.summary,
          total_parameters:
            reportContext.report_summary.total_parameters,
          flagged_parameters:
            reportContext.report_summary.flagged_parameters || [],
        }
      : null,

    laboratory_parameters: parameters
      .slice(0, 50)
      .map((item) => ({
        test_name: item.test_name,
        value: item.value,
        unit: item.unit,
        reference_range: item.reference_range || null,
        status: item.status,
      })),

    ecg_measurements: ecgMeasurements
      .slice(0, 30)
      .map((item) => ({
        label: item.label,
        raw_value: item.raw_value,
        status: item.status,
        reason: item.reason,
      })),
  };
}

// Generate questions according to report type.
function getSuggestedQuestions(reportType) {
  const type = (reportType || "").toUpperCase();

  if (type.includes("RFT") || type.includes("RENAL")) {
    return [
      "Explain my creatinine result.",
      "What do BUN and eGFR indicate?",
      "Which results are outside the report reference ranges?",
      "What is the purpose of a kidney function test?",
    ];
  }

  if (type.includes("CBC") || type.includes("BLOOD_COUNT")) {
    return [
      "Explain my hemoglobin result.",
      "What do RBC and WBC indicate?",
      "What does my platelet count mean?",
      "Which CBC results are outside the report reference ranges?",
    ];
  }

  if (type.includes("LFT") || type.includes("LIVER")) {
    return [
      "What do ALT and AST indicate?",
      "Explain my bilirubin result.",
      "What is the purpose of an LFT?",
      "Which liver test results are outside the report reference ranges?",
    ];
  }

  if (type.includes("ECG")) {
    return [
      "Explain the measurements in my ECG report.",
      "What does heart rate mean in an ECG?",
      "What is sinus rhythm?",
      "Explain the terms mentioned in my ECG report.",
    ];
  }

  if (type.includes("THYROID")) {
    return [
      "Explain my TSH result.",
      "What do T3 and T4 indicate?",
      "What is the purpose of a thyroid function test?",
      "Which thyroid results are outside the report reference ranges?",
    ];
  }

  if (type.includes("LIPID")) {
    return [
      "Explain my cholesterol results.",
      "What are HDL and LDL?",
      "What do triglycerides indicate?",
      "Which lipid results are outside the report reference ranges?",
    ];
  }

  return [
    "Explain the results in my uploaded report.",
    "Which values are outside the printed reference ranges?",
    "Explain the medical terms in my report.",
    "What questions should I ask my healthcare professional?",
  ];
}

const generalQuestions = [
  "What is a blood glucose test?",
  "Explain creatinine, BUN and eGFR.",
  "What do RBC, WBC and hemoglobin mean?",
  "What is a normal platelet count?",
];

function ChatAssistant({ reportContext }) {
  const [question, setQuestion] = useState("");

  const [messages, setMessages] = useState(() => {
    try {
      const savedMessages = localStorage.getItem(
        "medilens_chat_history"
      );

      return savedMessages ? JSON.parse(savedMessages) : [];
    } catch {
      return [];
    }
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    try {
      localStorage.setItem(
        "medilens_chat_history",
        JSON.stringify(messages)
      );
    } catch {
      setError("Unable to save chat history in this browser.");
    }
  }, [messages]);

  const reportType =
    reportContext?.report_classification?.report_type || "";

  const suggestedQuestions = reportContext
    ? getSuggestedQuestions(reportType)
    : generalQuestions;

  async function handleSubmit(event) {
    event.preventDefault();

    const currentQuestion = question.trim();

    if (!currentQuestion || loading) return;

    setLoading(true);
    setError("");
    setQuestion("");

    const conversationHistory = messages
      .filter(
        (message) =>
          ["user", "assistant"].includes(message.role) &&
          typeof message.content === "string"
      )
      .slice(-6)
      .map((message) => ({
        role: message.role,
        content: message.content,
      }));

    const currentReportContext =
      prepareReportContext(reportContext);

    setMessages((previousMessages) => [
      ...previousMessages,
      {
        id: Date.now(),
        role: "user",
        content: currentQuestion,
        timestamp: new Date().toISOString(),
      },
    ]);

    try {
      const data = await askMedicalQuestion(
        currentQuestion,
        conversationHistory,
        currentReportContext
      );

      setMessages((previousMessages) => [
        ...previousMessages,
        {
          id: Date.now() + 1,
          role: "assistant",
          content: data.answer || "No answer was generated.",
          sources: data.sources || [],
          source_references: data.source_references || [],
          retrieval_quality: data.retrieval_quality || null,
          graph_retrieval: data.graph_retrieval || null,
          disclaimer: data.disclaimer || "",
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  function clearChat() {
    if (loading) return;

    setMessages([]);
    setError("");
    setQuestion("");

    localStorage.removeItem("medilens_chat_history");
  }

  const trustedReferences = (references) =>
    (references || []).filter((source) =>
      isTrustedMedicalUrl(source.url)
    );

  const cardStyle =
    "rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-700 dark:bg-slate-800";

  const headingStyle =
    "font-semibold text-slate-800 dark:text-white";

  const mutedText =
    "text-slate-600 dark:text-slate-300";

  return (
    <div className="mx-auto mt-8 w-full max-w-4xl rounded-2xl border border-slate-200 bg-white p-5 shadow-md transition-colors sm:p-6 dark:border-slate-700 dark:bg-slate-900">

      {/* Header */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
            MediLens AI Assistant
          </h2>

          <p className={`mt-2 text-sm ${mutedText}`}>
            Ask questions about medical terms, health information
            and your uploaded report.
          </p>
        </div>

        <button
          type="button"
          onClick={clearChat}
          disabled={loading || (messages.length === 0 && !error)}
          className="rounded-lg bg-slate-100 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-200 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600"
        >
          New Conversation
        </button>
      </div>

      {/* Report Status */}
      <div className="mb-5 rounded-lg border border-blue-200 bg-blue-50 p-4 dark:border-blue-900 dark:bg-blue-950">
        {reportContext ? (
          <>
            <p className="font-semibold text-blue-900 dark:text-blue-200">
              Medical report connected
            </p>

            <p className="mt-1 text-sm text-blue-800 dark:text-blue-300">
              {reportType || "Processed medical report"}
              {" · "}
              {reportContext.analysis?.parameters?.length || 0}
              {" extracted laboratory parameters"}
            </p>

            <p className="mt-2 text-xs text-blue-700 dark:text-blue-400">
              Verify extracted values against your original report.
            </p>
          </>
        ) : (
          <>
            <p className="font-semibold text-slate-800 dark:text-white">
              No medical report connected
            </p>

            <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
              You can still ask general medical information questions.
            </p>
          </>
        )}
      </div>

      {/* Conversation */}
      <div className="mb-6 space-y-5">
        {messages.map((message) => (
          <div key={message.id}>
            {message.role === "user" ? (
              <div className="flex justify-end">
                <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-blue-600 p-4 text-white">
                  <p className="mb-2 text-xs font-semibold text-blue-100">
                    You
                  </p>

                  <p className="whitespace-pre-wrap">
                    {message.content}
                  </p>

                  {message.timestamp && (
                    <p className="mt-2 text-right text-xs text-blue-100">
                      {formatMessageTime(message.timestamp)}
                    </p>
                  )}
                </div>
              </div>
            ) : (
              <div className="flex justify-start">
                <div className="w-full max-w-[95%] rounded-2xl rounded-bl-sm border border-slate-200 bg-slate-50 p-5 dark:border-slate-700 dark:bg-slate-800">

                  <h3 className={headingStyle}>
                    MediLens AI
                  </h3>

                  {message.timestamp && (
                    <p className="mb-3 mt-1 text-xs text-slate-400 dark:text-slate-500">
                      {formatMessageTime(message.timestamp)}
                    </p>
                  )}

                  {/* AI Answer */}
                  <div className="prose prose-slate max-w-none leading-7 dark:prose-invert">
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        ul: ({ children }) => (
                          <ul className="my-3 list-disc pl-6">
                            {children}
                          </ul>
                        ),
                        ol: ({ children }) => (
                          <ol className="my-3 list-decimal pl-6">
                            {children}
                          </ol>
                        ),
                        li: ({ children }) => (
                          <li className="mb-1">{children}</li>
                        ),
                        p: ({ children }) => (
                          <p className="mb-3">{children}</p>
                        ),
                        strong: ({ children }) => (
                          <strong className="font-semibold">
                            {children}
                          </strong>
                        ),
                      }}
                    >
                      {message.content.replace(
                        /(^|\n)\\?\*\s+/g,
                        "$1- "
                      )}
                    </ReactMarkdown>
                  </div>

                  {/* ChromaDB Sources */}
                  {message.sources?.length > 0 && (
                    <div className="mt-5">
                      <h4 className={headingStyle}>
                        Retrieved Knowledge Sources
                      </h4>

                      <ul className="mt-2 list-disc pl-6 text-slate-600 dark:text-slate-300">
                        {message.sources.map((source, index) => (
                          <li key={index}>{source}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* ChromaDB Retrieval Quality */}
                  {message.retrieval_quality && (
                    <div className="mt-4 rounded-lg border border-slate-200 bg-slate-100 p-3 dark:border-slate-600 dark:bg-slate-900">
                      <h4 className="mb-2 text-sm font-semibold text-slate-700 dark:text-slate-200">
                        Knowledge Retrieval Details
                      </h4>

                      <p className="mb-2 text-sm text-green-700 dark:text-green-400">
                        {message.retrieval_quality.label}
                      </p>

                      <div className="grid grid-cols-2 gap-3 text-sm">
                        <div>
                          <p className="text-slate-500 dark:text-slate-400">
                            Retrieved chunks
                          </p>

                          <p className="font-semibold text-slate-800 dark:text-white">
                            {message.retrieval_quality.retrieved_chunks}
                          </p>
                        </div>

                        <div>
                          <p className="text-slate-500 dark:text-slate-400">
                            Unique sources
                          </p>

                          <p className="font-semibold text-slate-800 dark:text-white">
                            {message.retrieval_quality.unique_sources}
                          </p>
                        </div>
                      </div>

                      <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                        Retrieval statistics do not measure medical
                        accuracy or diagnostic confidence.
                      </p>
                    </div>
                  )}

                  {/* Medical Knowledge Graph */}
                  {message.graph_retrieval && (
                    <div className="mt-4 rounded-lg border border-purple-200 bg-purple-50 p-4 dark:border-purple-900 dark:bg-purple-950">

                      <h4 className="font-semibold text-purple-900 dark:text-purple-200">
                        Medical Knowledge Graph
                      </h4>

                      <div className="mt-3 grid grid-cols-2 gap-3">
                        <div>
                          <p className="text-sm text-purple-700 dark:text-purple-300">
                            Retrieved concepts
                          </p>

                          <p className="text-xl font-bold text-purple-900 dark:text-purple-100">
                            {message.graph_retrieval.retrieved_concepts ?? 0}
                          </p>
                        </div>

                        <div>
                          <p className="text-sm text-purple-700 dark:text-purple-300">
                            Retrieval status
                          </p>

                          <p className="font-semibold text-purple-900 dark:text-purple-100">
                            {message.graph_retrieval.status || "Unknown"}
                          </p>
                        </div>
                      </div>

                      {/* Actual Retrieved Concepts */}
                      {message.graph_retrieval.concepts?.length > 0 && (
                        <div className="mt-4">
                          <h5 className="mb-2 text-sm font-semibold text-purple-900 dark:text-purple-200">
                            Related Medical Concepts
                          </h5>

                          <div className="flex flex-wrap gap-2">
                            {message.graph_retrieval.concepts.map(
                              (concept, index) => (
                                <span
                                  key={concept.id || index}
                                  className="rounded-full border border-purple-200 bg-white px-3 py-1 text-sm text-purple-800 dark:border-purple-800 dark:bg-slate-800 dark:text-purple-200"
                                >
                                  {concept.name || concept.id}
                                </span>
                              )
                            )}
                          </div>
                        </div>
                      )}

                      <p className="mt-3 text-xs text-purple-700 dark:text-purple-300">
                        These relationships provide supplementary
                        educational context. They are not clinical
                        evidence or a medical diagnosis.
                      </p>
                    </div>
                  )}

                  {/* Trusted Medical References */}
                  {trustedReferences(message.source_references).length > 0 && (
                    <div className="mt-5 border-t border-slate-200 pt-4 dark:border-slate-700">
                      <h4 className={`mb-3 ${headingStyle}`}>
                        Medical References
                      </h4>

                      <div className="space-y-3">
                        {trustedReferences(message.source_references).map(
                          (source, index) => (
                            <div
                              key={`${source.url}-${index}`}
                              className="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-600 dark:bg-slate-900"
                            >
                              <a
                                href={source.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-sm font-medium text-blue-600 hover:underline dark:text-blue-400"
                              >
                                {source.title || "Medical Reference"}
                              </a>

                              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                                {source.source || "Trusted medical information"}
                              </p>
                            </div>
                          )
                        )}
                      </div>
                    </div>
                  )}

                  {/* Disclaimer */}
                  {message.disclaimer && (
                    <p className="mt-5 border-t border-slate-200 pt-3 text-sm text-slate-500 dark:border-slate-700 dark:text-slate-400">
                      {message.disclaimer}
                    </p>
                  )}

                </div>
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Loading */}
      {loading && (
        <p className="mb-4 animate-pulse text-blue-600 dark:text-blue-400">
          MediLens AI is preparing your answer...
        </p>
      )}

      {/* Error */}
      {error && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300">
          {error}
        </div>
      )}

      {/* Dynamic Suggested Questions */}
      {messages.length === 0 && (
        <div className="mb-5">
          <h3 className="mb-3 text-sm font-semibold text-slate-700 dark:text-slate-200">
            {reportContext
              ? "Questions about your report"
              : "Suggested Questions"}
          </h3>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {suggestedQuestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                disabled={loading}
                onClick={() => setQuestion(suggestion)}
                className="rounded-lg border border-slate-200 p-3 text-left text-sm text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:border-blue-700 dark:hover:bg-slate-800"
              >
                {suggestion}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Question Input */}
      <form onSubmit={handleSubmit}>
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder={
            reportContext
              ? "Ask a question about your uploaded report..."
              : "Ask your medical question..."
          }
          rows={3}
          maxLength={2000}
          disabled={loading}
          className="w-full resize-none rounded-xl border border-slate-300 bg-white p-4 text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-slate-100 dark:border-slate-600 dark:bg-slate-800 dark:text-white dark:placeholder:text-slate-500 dark:disabled:bg-slate-900"
        />

        <button
          type="submit"
          disabled={loading || !question.trim()}
          className="mt-3 rounded-lg bg-blue-600 px-6 py-3 font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-slate-400 dark:disabled:bg-slate-700"
        >
          {loading ? "Generating answer..." : "Send Message"}
        </button>
      </form>

      <p className="mt-4 text-center text-xs text-slate-400 dark:text-slate-500">
        MediLens AI provides educational information, not medical diagnosis.
      </p>
    </div>
  );
}

export default ChatAssistant;
