import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import "./styles.css";

const RAG_SERVICE_URL = import.meta.env.VITE_RAG_SERVICE_URL ?? "/rag";

export default function PdfImport() {
  const [files, setFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState([]);
  const [stats, setStats] = useState(null);

  const onDrop = useCallback((acceptedFiles) => {
    setFiles((prev) => [...prev, ...acceptedFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
    },
    multiple: true,
  });

  const removeFile = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const uploadSingle = async (file) => {
    const formData = new FormData();
    formData.append("file", file);

    const token = localStorage.getItem("pacs_token");
    const res = await fetch(`${RAG_SERVICE_URL}/upload/pdf`, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    });

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: "Upload failed" }));
      throw new Error(error.detail || `Upload failed: ${res.status}`);
    }

    return res.json();
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);
    setResults([]);
    setStats(null);

    const startTime = Date.now();
    const uploadResults = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      try {
        const result = await uploadSingle(file);
        uploadResults.push({
          filename: file.name,
          status: "success",
          ...result,
        });
      } catch (error) {
        uploadResults.push({
          filename: file.name,
          status: "error",
          error: error.message,
        });
      }
    }

    const duration = ((Date.now() - startTime) / 1000).toFixed(1);
    const successCount = uploadResults.filter((r) => r.status === "success").length;

    setResults(uploadResults);
    setStats({
      total: files.length,
      success: successCount,
      failed: files.length - successCount,
      duration,
    });
    setUploading(false);
  };

  const handleClear = () => {
    setFiles([]);
    setResults([]);
    setStats(null);
  };

  return (
    <div className="pdf-import-container">
      <h1>Import PDF to RAG</h1>
      <p className="subtitle">
        Upload PDF reports to OCR, chunk, and store in database
      </p>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? "active" : ""}`}
      >
        <input {...getInputProps()} />
        {isDragActive ? (
          <p>Drop PDF files here...</p>
        ) : (
          <div>
            <p>Drag & drop PDF files here</p>
            <p className="hint">or click to select files</p>
          </div>
        )}
      </div>

      {/* File list */}
      {files.length > 0 && (
        <div className="file-list">
          <h3>Selected Files ({files.length})</h3>
          <div className="files">
            {files.map((file, index) => (
              <div key={index} className="file-item">
                <span className="filename">{file.name}</span>
                <span className="filesize">
                  {(file.size / 1024).toFixed(1)} KB
                </span>
                <button
                  className="btn-remove"
                  onClick={() => removeFile(index)}
                  disabled={uploading}
                >
                  ×
                </button>
              </div>
            ))}
          </div>

          <div className="actions">
            <button
              className="btn-upload"
              onClick={handleUpload}
              disabled={uploading}
            >
              {uploading
                ? "Uploading..."
                : `Upload ${files.length} PDF${files.length > 1 ? "s" : ""}`}
            </button>
            <button
              className="btn-clear"
              onClick={handleClear}
              disabled={uploading}
            >
              Clear All
            </button>
          </div>
        </div>
      )}

      {/* Stats */}
      {stats && (
        <div className="stats">
          <h3>Import Summary</h3>
          <div className="stats-grid">
            <div className="stat">
              <span className="stat-value">{stats.total}</span>
              <span className="stat-label">Total</span>
            </div>
            <div className="stat success">
              <span className="stat-value">{stats.success}</span>
              <span className="stat-label">Success</span>
            </div>
            <div className="stat failed">
              <span className="stat-value">{stats.failed}</span>
              <span className="stat-label">Failed</span>
            </div>
            <div className="stat">
              <span className="stat-value">{stats.duration}s</span>
              <span className="stat-label">Duration</span>
            </div>
          </div>
        </div>
      )}

      {/* Results */}
      {results.length > 0 && (
        <div className="results">
          <h3>Import Results</h3>
          <table>
            <thead>
              <tr>
                <th>Filename</th>
                <th>Patient</th>
                <th>Study</th>
                <th>Text</th>
                <th>Duration</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {results.map((result, index) => (
                <tr key={index} className={result.status}>
                  <td>{result.filename}</td>
                  <td>{result.patient_name || result.patient_id || "-"}</td>
                  <td>{result.study_id || "-"}</td>
                  <td>
                    {result.text_length
                      ? `${result.text_length} chars`
                      : "-"}
                  </td>
                  <td>
                    {result.duration_seconds
                      ? `${result.duration_seconds}s`
                      : "-"}
                  </td>
                  <td>
                    <span className={`status-badge ${result.status}`}>
                      {result.status === "success" ? "✓ OK" : "✗ Error"}
                    </span>
                    {result.error && (
                      <span className="error-msg">{result.error}</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
