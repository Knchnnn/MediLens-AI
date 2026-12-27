
import { useState, useEffect } from "react";
import { uploadMedicalFile } from "../services/uploadService";

function MedicalUpload({ onReportProcessed, token }) {
  const [file, setFile] = useState(null);
  const [imageKind, setImageKind] = useState("other");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [previewUrl, setPreviewUrl] = useState(null);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];

    setResult(null);
    setError("");
    setFile(null);

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);

    if (!selectedFile) return;

    const allowedTypes = [
      "application/pdf",
      "image/jpeg",
      "image/png",
      "application/dicom",
    ];

    const isDicom = selectedFile.name.toLowerCase().endsWith(".dcm");

    if (!allowedTypes.includes(selectedFile.type) && !isDicom) {
      setError("Please select a PDF, JPG, PNG or DICOM file.");
      return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("File size must be below 10 MB.");
      return;
    }

    setFile(selectedFile);

    if (
      selectedFile.type === "image/jpeg" ||
      selectedFile.type === "image/png"
    ) {
      setPreviewUrl(URL.createObjectURL(selectedFile));
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a medical file first.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const data = await uploadMedicalFile(file, imageKind, token);

      setResult(data);

      if (onReportProcessed) {
        onReportProcessed({
          filename: data.filename,
          file_type: data.result?.file_type,
          report_classification: data.result?.report_classification,
          analysis: data.result?.analysis,
          report_summary: data.result?.report_summary,
          ecg_validation: data.result?.ecg_validation,
          extracted_text: data.result?.extracted_text,
        });
      }
    } catch (err) {
      setError(err.message || "File processing failed.");
    } finally {
      setLoading(false);
    }
  };

  const processed = result?.result;
  const analysis = processed?.analysis;
  const classification = processed?.report_classification;
  const reportSummary = processed?.report_summary;
  const ecg = processed?.ecg_validation;
  const ocr = processed?.ocr_confidence;

  const parameters = analysis?.parameters || [];

  const card =
    "bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-5";

  const heading = "font-bold text-slate-800 dark:text-white";

  const paragraph = "text-slate-600 dark:text-slate-300";

  const getStatusColor = (status = "") => {
    if (status.includes("Above") || status.includes("Below")) {
      return "text-amber-700 bg-amber-50 dark:text-amber-300 dark:bg-amber-950";
    }

    if (status.includes("mismatch") || status.includes("Needs")) {
      return "text-red-700 bg-red-50 dark:text-red-300 dark:bg-red-950";
    }

    if (status.includes("Within")) {
      return "text-green-700 bg-green-50 dark:text-green-300 dark:bg-green-950";
    }

    return "text-slate-700 bg-slate-100 dark:text-slate-200 dark:bg-slate-700";
  };

  return (
    <section className="bg-white dark:bg-slate-900 p-6 md:p-8 rounded-xl border border-slate-200 dark:border-slate-700 shadow-sm transition-colors">

      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-slate-800 dark:text-white">
          MediLens AI
        </h2>

        <p className={`${paragraph} mt-2`}>
          Upload a medical report or image for AI-assisted processing
          and information extraction.
        </p>
      </div>

      {/* Image Category */}
      <div className="mt-6">
        <label className={`block text-sm font-semibold mb-2 ${heading}`}>
          Select medical file category
        </label>

        <select
          value={imageKind}
          onChange={(event) => setImageKind(event.target.value)}
          className="w-full border border-slate-300 dark:border-slate-600 rounded-lg p-3 bg-white dark:bg-slate-800 text-slate-800 dark:text-white"
        >
          <option value="other">Other medical image</option>
          <option value="document">Scanned document</option>
          <option value="wound">Wound</option>
          <option value="scar">Scar</option>
          <option value="xray">X-ray</option>
          <option value="mri">MRI</option>
          <option value="ct">CT scan</option>
        </select>
      </div>

      {/* File Upload */}
      <div className="mt-5 border-2 border-dashed border-blue-300 dark:border-blue-700 rounded-xl p-8 text-center bg-blue-50/30 dark:bg-slate-800">
        <div className="text-4xl mb-3">📄</div>

        <label className="cursor-pointer text-blue-700 dark:text-blue-400 font-semibold">
          Choose a medical file

          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png,.dcm,application/pdf,image/jpeg,image/png"
            onChange={handleFileChange}
            className="hidden"
          />
        </label>

        <p className="text-sm text-slate-400 mt-2">
          PDF, JPG, PNG or DICOM · Maximum 10 MB
        </p>

        {file && (
          <p className="mt-4 text-sm text-slate-700 dark:text-slate-200 font-medium">
            Selected: {file.name}
          </p>
        )}
      </div>

      {/* Image Preview */}
      {previewUrl && (
        <div className="mt-5 border border-slate-200 dark:border-slate-700 rounded-xl p-4 bg-slate-50 dark:bg-slate-800">
          <h3 className={`${heading} mb-3`}>
            Medical Image Preview
          </h3>

          <img
            src={previewUrl}
            alt="Selected medical image preview"
            className="max-h-80 mx-auto rounded-lg object-contain"
          />

          <p className="text-xs text-slate-500 dark:text-slate-400 mt-3 text-center">
            Preview only. No medical image interpretation has been performed.
          </p>
        </div>
      )}

      {/* Upload Button */}
      <button
        onClick={handleUpload}
        disabled={!file || loading}
        className="mt-5 bg-blue-700 hover:bg-blue-800 disabled:bg-slate-400 text-white px-6 py-3 rounded-lg font-semibold transition"
      >
        {loading ? "Processing..." : "Upload and Process"}
      </button>

      {/* Error */}
      {error && (
        <p className="mt-4 text-red-600 dark:text-red-300 bg-red-50 dark:bg-red-950 p-3 rounded-lg text-sm">
          {error}
        </p>
      )}

      {/* Results */}
      {processed && (
        <div className="mt-8 space-y-5">

          {/* Success */}
          <div className="bg-green-50 dark:bg-green-950 border border-green-200 dark:border-green-800 rounded-xl p-5">
            <h3 className="font-bold text-green-800 dark:text-green-300 text-lg">
              ✓ File processed successfully
            </h3>

            <p className={`text-sm mt-2 ${paragraph}`}>
              File: {result.filename}
            </p>

            <p className={`text-sm mt-1 ${paragraph}`}>
              Type: {processed.file_type}
            </p>

            {processed.image_dimensions && (
              <p className={`text-sm mt-1 ${paragraph}`}>
                Dimensions: {processed.image_dimensions.width}
                {" × "}
                {processed.image_dimensions.height}
              </p>
            )}
          </div>

          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">

            <div className={card}>
              <p className={`text-sm font-medium ${paragraph}`}>
                OCR Confidence
              </p>

              <h3 className="text-3xl font-bold text-blue-700 dark:text-blue-400 mt-2">
                {ocr ? `${ocr.average_score}%` : "N/A"}
              </h3>

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
                {ocr?.recognized_word_count ?? 0} words recognized
              </p>
            </div>

            <div className={card}>
              <p className={`text-sm font-medium ${paragraph}`}>
                Report Type
              </p>

              <h3 className={`text-xl mt-3 ${heading}`}>
                {classification?.report_type || "Not classified"}
              </h3>

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
                Automatic keyword-based classification
              </p>
            </div>

            <div className={card}>
              <p className={`text-sm font-medium ${paragraph}`}>
                Extracted Parameters
              </p>

              <h3 className="text-3xl font-bold text-blue-700 dark:text-blue-400 mt-2">
                {analysis?.total_parameters_found ?? 0}
              </h3>

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">
                Laboratory values detected
              </p>
            </div>

          </div>

          {/* Medical Report Summary */}
          {reportSummary && (
            <div className="border border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-slate-800 rounded-xl p-5">
              <h4 className="font-bold text-blue-900 dark:text-blue-300 text-lg">
                Medical Report Summary
              </h4>

              <p className={`${paragraph} mt-3`}>
                {reportSummary.summary}
              </p>

              <p className={`${paragraph} mt-4 text-sm font-semibold`}>
                Total Parameters: {reportSummary.total_parameters}
              </p>

              {reportSummary.flagged_parameters?.length > 0 && (
                <div className="mt-4">
                  <h5 className="font-semibold text-amber-800 dark:text-amber-300">
                    Parameters Outside Report Reference Ranges
                  </h5>

                  <ul className="mt-2 space-y-2">
                    {reportSummary.flagged_parameters.map((item, index) => (
                      <li
                        key={index}
                        className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg p-3 text-sm"
                      >
                        <strong className="text-slate-800 dark:text-white">
                          {item.test_name}
                        </strong>
                        <span className={paragraph}>
                          {" : "}
                          {item.value} {item.unit}
                        </span>

                        <p className="text-amber-700 dark:text-amber-300 mt-1">
                          {item.status}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-4">
                {reportSummary.message}
              </p>
            </div>
          )}

          {/* Report Classification */}
          {classification && (
            <div className={card}>
              <h4 className={`text-lg ${heading}`}>
                Report Classification
              </h4>

              <p className={`mt-3 text-sm ${paragraph}`}>
                <strong>Report Type:</strong> {classification.report_type}
              </p>

              <p className={`mt-2 text-sm ${paragraph}`}>
                <strong>Detected Sections:</strong>{" "}
                {classification.detected_sections?.join(", ") || "None"}
              </p>

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-3">
                {classification.message}
              </p>
            </div>
          )}

          {/* Laboratory Results */}
          {parameters.length > 0 && (
            <div className={card}>
              <div className="flex flex-wrap justify-between items-center gap-2 mb-4">
                <h4 className={`text-lg ${heading}`}>
                  Laboratory Results
                </h4>

                <span className="text-sm bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 px-3 py-1 rounded-full">
                  {parameters.length} Parameters
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-sm border-collapse">
                  <thead>
                    <tr className="bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-white">
                      <th className="p-3 text-left">Test</th>
                      <th className="p-3 text-left">Value</th>
                      <th className="p-3 text-left">Reference Range</th>
                      <th className="p-3 text-left">Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {parameters.map((item, index) => (
                      <tr
                        key={`${item.test_name}-${index}`}
                        className="border-b border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
                      >
                        <td className="p-3 font-medium text-slate-800 dark:text-white">
                          {item.test_name}
                        </td>

                        <td className={paragraph + " p-3"}>
                          {item.value} {item.unit}
                        </td>

                        <td className={paragraph + " p-3"}>
                          {item.reference_range
                            ? `${item.reference_range.minimum} - ${item.reference_range.maximum}`
                            : "Not provided"}
                        </td>

                        <td className="p-3">
                          <span
                            className={`px-2 py-1 rounded-md text-xs font-semibold ${getStatusColor(item.status)}`}
                          >
                            {item.status}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="text-xs text-slate-500 dark:text-slate-400 mt-4">
                Status compares extracted values with reference ranges
                printed in the report. Extracted values should be
                verified against the original report. This is not a
                medical diagnosis.
              </p>
            </div>
          )}

          {/* ECG Validation */}
          {ecg && (
            <div className="bg-blue-50 dark:bg-slate-800 border border-blue-200 dark:border-blue-800 rounded-xl p-5">
              <h4 className="font-bold text-blue-900 dark:text-blue-300 text-lg">
                ECG OCR Validation
              </h4>

              <p className={`text-sm mt-2 ${paragraph}`}>
                Review the extracted ECG measurements below.
              </p>

              <div className="overflow-x-auto mt-4">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-white dark:bg-slate-700 text-slate-800 dark:text-white">
                      <th className="p-3 text-left">Parameter</th>
                      <th className="p-3 text-left">Extracted Value</th>
                      <th className="p-3 text-left">Validation</th>
                    </tr>
                  </thead>

                  <tbody>
                    {ecg.measurements?.map((item, index) => (
                      <tr
                        key={index}
                        className="border-t border-blue-100 dark:border-slate-700"
                      >
                        <td className={`p-3 font-medium ${heading}`}>
                          {item.label}
                        </td>

                        <td className={`p-3 ${paragraph}`}>
                          {item.raw_value}
                        </td>

                        <td className={`p-3 ${paragraph}`}>
                          <span className="font-semibold">
                            {item.status}
                          </span>

                          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                            {item.reason}
                          </p>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <p className="text-xs text-slate-600 dark:text-slate-400 mt-4">
                Formatting validation only. Verify measurements against
                the original ECG report. This is not an ECG diagnosis.
              </p>
            </div>
          )}

          {/* Extracted Text */}
          {processed.extracted_text && (
            <details className={card}>
              <summary className={`font-bold cursor-pointer ${heading}`}>
                View Extracted OCR Text
              </summary>

              <pre className="bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-700 rounded-lg p-4 text-sm whitespace-pre-wrap overflow-auto max-h-96 mt-4 text-slate-700 dark:text-slate-200">
                {processed.extracted_text}
              </pre>
            </details>
          )}

          {/* Messages */}
          {analysis?.message && (
            <p className={`text-sm ${paragraph}`}>
              {analysis.message}
            </p>
          )}

          {processed.message && (
            <p className={`text-sm ${paragraph}`}>
              {processed.message}
            </p>
          )}

          {/* Safety Notice */}
          <div className="bg-amber-50 dark:bg-amber-950 border border-amber-200 dark:border-amber-800 rounded-xl p-4">
            <p className="text-sm text-amber-900 dark:text-amber-200">
              <strong>Important:</strong> OCR and extracted laboratory
              values may contain errors. Always verify the results
              against the original medical report and consult a
              qualified healthcare professional for interpretation.
              MediLens AI does not provide a medical diagnosis.
            </p>
          </div>

        </div>
      )}

    </section>
  );
}

export default MedicalUpload;
