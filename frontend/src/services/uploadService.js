
const API_URL = "http://127.0.0.1:8000";

export async function uploadMedicalFile(
  file,
  imageKind = "other",
  token
) {
  if (!token) {
    throw new Error("Please log in before uploading a report.");
  }

  const formData = new FormData();

  formData.append("file", file);
  formData.append("image_kind", imageKind);

  const response = await fetch(`${API_URL}/api/upload`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: formData,
  });

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Upload failed");
  }

  return data;
}

export async function visualizeDicomVolume(files) {
  const formData = new FormData();

  files.forEach((file) => {
    formData.append("files", file);
  });

  const response = await fetch(
    `${API_URL}/api/visualize-volume`,
    {
      method: "POST",
      body: formData,
    }
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Volume visualization failed");
  }

  return data;
}

export async function getVolumeSlice(volumeId, view, index) {
  const response = await fetch(
    `${API_URL}/api/volume-slice/${volumeId}?view=${view}&index=${index}`
  );

  const data = await response.json();

  if (!response.ok) {
    throw new Error(data.detail || "Unable to load slice");
  }

  return data;
}
