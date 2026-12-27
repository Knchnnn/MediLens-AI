
import { useState } from "react";

import {
  visualizeDicomVolume,
  getVolumeSlice,
} from "../services/uploadService";

import "./DicomViewer.css";

function DicomViewer() {
  const [files, setFiles] = useState([]);
  const [result, setResult] = useState(null);
  const [sliceImages, setSliceImages] = useState({});
  const [sliceIndices, setSliceIndices] = useState({});
  const [loading, setLoading] = useState(false);
  const [sliceLoading, setSliceLoading] = useState({});
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  const handleFiles = (selectedFiles) => {
    const selected = Array.from(selectedFiles);

    const dicomFiles = selected.filter((file) =>
      file.name.toLowerCase().endsWith(".dcm")
    );

    setFiles(dicomFiles);
    setResult(null);
    setSliceImages({});
    setSliceIndices({});
    setError("");

    if (dicomFiles.length !== selected.length) {
      setError("Only .dcm files are accepted.");
    }
  };

  const loadSlice = async (volumeId, view, index) => {
    try {
      setSliceLoading((previous) => ({
        ...previous,
        [view]: true,
      }));

      const data = await getVolumeSlice(volumeId, view, index);

      setSliceImages((previous) => ({
        ...previous,
        [view]: data.image,
      }));
    } catch (err) {
      setError(err.message || `Unable to load ${view} slice.`);
    } finally {
      setSliceLoading((previous) => ({
        ...previous,
        [view]: false,
      }));
    }
  };

  const handleVisualize = async () => {
    if (files.length < 2) {
      setError("Please select at least 2 DICOM files.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setResult(null);
      setSliceImages({});

      const data = await visualizeDicomVolume(files);

      setResult(data);

      const [depth, height, width] =
        data.visualization.volume_shape;

      const initialIndices = {
        axial: Math.floor(depth / 2),
        coronal: Math.floor(height / 2),
        sagittal: Math.floor(width / 2),
      };

      setSliceIndices(initialIndices);

      await Promise.all([
        loadSlice(data.volume_id, "axial", initialIndices.axial),
        loadSlice(data.volume_id, "coronal", initialIndices.coronal),
        loadSlice(data.volume_id, "sagittal", initialIndices.sagittal),
      ]);
    } catch (err) {
      setError(err.message || "Volume visualization failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSliceChange = (view, index) => {
    const selectedIndex = Number(index);

    setSliceIndices((previous) => ({
      ...previous,
      [view]: selectedIndex,
    }));

    if (result?.volume_id) {
      loadSlice(result.volume_id, view, selectedIndex);
    }
  };

  const handleClear = () => {
    setFiles([]);
    setResult(null);
    setSliceImages({});
    setSliceIndices({});
    setError("");
  };

  const dimensions = result?.visualization?.volume_shape;

  const viewConfig = dimensions
    ? [
        {
          name: "axial",
          label: "Axial View",
          total: dimensions[0],
        },
        {
          name: "coronal",
          label: "Coronal View",
          total: dimensions[1],
        },
        {
          name: "sagittal",
          label: "Sagittal View",
          total: dimensions[2],
        },
      ]
    : [];

  const cardStyle =
    "rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition-colors dark:border-slate-700 dark:bg-slate-800";

  const headingStyle =
    "font-semibold text-slate-800 dark:text-white";

  const paragraphStyle =
    "text-sm text-slate-600 dark:text-slate-300";

  const buttonStyle =
    "rounded-lg px-4 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50";

  return (
    <div className="mt-8 space-y-6 text-slate-800 transition-colors dark:text-slate-100">

      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-700 dark:bg-slate-900">

        <div>
          <span className="text-xs font-bold tracking-widest text-blue-600 dark:text-blue-400">
            MEDICAL IMAGING
          </span>

          <h2 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
            3D Medical Image Viewer
          </h2>

          <p className="mt-2 max-w-xl text-sm text-slate-600 dark:text-slate-300">
            Reconstruct and explore medical imaging slices
            through multiple anatomical views.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-full bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:bg-blue-950 dark:text-blue-300">
          <span className="h-2 w-2 rounded-full bg-blue-500"></span>
          Imaging Workspace
        </div>
      </div>

      {/* Upload Area */}
      <div
        className={`rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
          dragging
            ? "border-blue-500 bg-blue-50 dark:bg-blue-950/40"
            : "border-slate-300 bg-white dark:border-slate-600 dark:bg-slate-900"
        }`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
      >
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-blue-100 text-3xl text-blue-700 dark:bg-blue-950 dark:text-blue-300">
          ↑
        </div>

        <h3 className="mt-4 text-lg font-semibold text-slate-800 dark:text-white">
          Upload DICOM Series
        </h3>

        <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
          Drag and drop your DICOM files here, or browse your computer.
        </p>

        <label className="mt-5 inline-block cursor-pointer rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-blue-700">
          Browse Files

          <input
            type="file"
            accept=".dcm"
            multiple
            hidden
            onChange={(e) => handleFiles(e.target.files)}
          />
        </label>

        <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
          Supported format: DICOM (.dcm)
        </p>
      </div>

      {/* Selected Files */}
      <div className={cardStyle}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className={paragraphStyle}>
            <strong className="text-lg text-blue-600 dark:text-blue-400">
              {files.length}
            </strong>{" "}
            DICOM files selected
          </p>

          {files.length > 0 && (
            <button
              className={`${buttonStyle} bg-red-50 text-red-600 hover:bg-red-100 dark:bg-red-950 dark:text-red-300 dark:hover:bg-red-900`}
              onClick={handleClear}
              disabled={loading}
            >
              Clear files
            </button>
          )}
        </div>

        {files.length > 0 && (
          <div className="mt-4 space-y-2">
            {files.slice(0, 5).map((file, index) => (
              <div
                className="flex items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-700 dark:bg-slate-700 dark:text-slate-200"
                key={`${file.name}-${index}`}
              >
                <span>▣</span>
                <span className="break-all">{file.name}</span>
              </div>
            ))}

            {files.length > 5 && (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                + {files.length - 5} more files
              </p>
            )}
          </div>
        )}
      </div>

      {/* Generate Volume */}
      <button
        className="w-full rounded-lg bg-blue-600 px-5 py-3 font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        onClick={handleVisualize}
        disabled={loading || files.length < 2}
      >
        {loading ? "Reconstructing Volume..." : "Generate Volume Views"}
      </button>

      {/* Processing */}
      {loading && (
        <div className="rounded-xl border border-blue-200 bg-blue-50 p-5 text-center dark:border-blue-900 dark:bg-blue-950">
          <div className="loader mx-auto"></div>
          <p className="mt-3 text-sm text-blue-700 dark:text-blue-300">
            Processing DICOM slices...
          </p>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950 dark:text-red-300">
          {error}
        </div>
      )}

      {/* Visualization Result */}
      {result && (
        <div className="space-y-5">

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <span className="text-xs font-bold tracking-widest text-blue-600 dark:text-blue-400">
                RECONSTRUCTION RESULT
              </span>

              <h3 className="mt-1 text-xl font-bold text-slate-900 dark:text-white">
                Interactive Volume Viewer
              </h3>
            </div>

            <span className="rounded-full bg-green-100 px-3 py-1 text-sm font-medium text-green-700 dark:bg-green-950 dark:text-green-300">
              ● Generated
            </span>
          </div>

          {/* Volume Information */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className={cardStyle}>
              <p className={paragraphStyle}>Volume Dimensions</p>
              <p className="mt-2 text-xl font-bold text-blue-600 dark:text-blue-400">
                {dimensions.join(" × ")}
              </p>
            </div>

            <div className={cardStyle}>
              <p className={paragraphStyle}>Selected Files</p>
              <p className="mt-2 text-xl font-bold text-blue-600 dark:text-blue-400">
                {files.length}
              </p>
            </div>
          </div>

          {/* Anatomical Views */}
          <div className="grid gap-5 xl:grid-cols-3">

            {viewConfig.map((view) => (
              <div className={cardStyle} key={view.name}>

                <div className="flex items-center justify-between gap-2">
                  <h4 className={headingStyle}>
                    {view.label}
                  </h4>

                  <span className="rounded bg-slate-100 px-2 py-1 text-xs font-medium text-slate-500 dark:bg-slate-700 dark:text-slate-300">
                    2D VIEW
                  </span>
                </div>

                {/* Image Workspace */}
                <div className="mt-4 flex min-h-64 items-center justify-center overflow-hidden rounded-lg border border-slate-700 bg-black p-2">
                  {sliceImages[view.name] ? (
                    <img
                      src={sliceImages[view.name]}
                      alt={`${view.label} medical imaging slice`}
                      className="max-h-80 max-w-full object-contain"
                    />
                  ) : (
                    <p className="text-sm text-slate-400">
                      {sliceLoading[view.name]
                        ? "Loading slice..."
                        : "No slice available"}
                    </p>
                  )}
                </div>

                {/* Slice Controls */}
                <div className="mt-4 space-y-3">

                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">
                    Slice: {(sliceIndices[view.name] ?? 0) + 1} / {view.total}
                  </label>

                  <input
                    type="range"
                    min="0"
                    max={view.total - 1}
                    value={sliceIndices[view.name] ?? 0}
                    onChange={(e) =>
                      handleSliceChange(view.name, e.target.value)
                    }
                    disabled={sliceLoading[view.name]}
                    className="w-full cursor-pointer accent-blue-600"
                  />

                  <div className="flex gap-2">
                    <button
                      className={`${buttonStyle} flex-1 bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-700 dark:text-slate-200 dark:hover:bg-slate-600`}
                      onClick={() =>
                        handleSliceChange(
                          view.name,
                          Math.max(0, sliceIndices[view.name] - 1)
                        )
                      }
                      disabled={
                        sliceIndices[view.name] === 0 ||
                        sliceLoading[view.name]
                      }
                    >
                      Previous
                    </button>

                    <button
                      className={`${buttonStyle} flex-1 bg-blue-600 text-white hover:bg-blue-700`}
                      onClick={() =>
                        handleSliceChange(
                          view.name,
                          Math.min(
                            view.total - 1,
                            sliceIndices[view.name] + 1
                          )
                        )
                      }
                      disabled={
                        sliceIndices[view.name] === view.total - 1 ||
                        sliceLoading[view.name]
                      }
                    >
                      Next
                    </button>
                  </div>
                </div>
              </div>
            ))}

          </div>

          {/* Disclaimer */}
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900 dark:bg-amber-950 dark:text-amber-300">
            These reconstructed views are for technical visualization
            and research purposes only. They do not provide a medical
            diagnosis.
          </div>

        </div>
      )}
    </div>
  );
}

export default DicomViewer;
