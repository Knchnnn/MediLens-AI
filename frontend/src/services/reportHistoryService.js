const API_BASE_URL = "http://127.0.0.1:8000/api";

export async function getReportHistory(token) {
  if (!token) {
    throw new Error("Authentication token is missing.");
  }

  const response = await fetch(`${API_BASE_URL}/reports`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to load medical report history."
    );
  }

  return data;
}

export async function deleteMedicalReport(reportId, token) {
  if (!token) {
    throw new Error("Authentication token is missing.");
  }

  const response = await fetch(
    `${API_BASE_URL}/reports/${reportId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(
      data.detail || "Unable to delete medical report."
    );
  }

  return data;
}