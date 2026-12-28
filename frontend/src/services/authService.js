
const API_BASE_URL = "http://127.0.0.1:8000/api";

// Common API response handler
async function handleResponse(response, defaultMessage) {
  let data;

  try {
    data = await response.json();
  } catch {
    throw new Error("Invalid response received from the server.");
  }

  if (!response.ok) {
    const detail = data?.detail;

    const message = Array.isArray(detail)
      ? detail.map((item) => item.msg).join(", ")
      : detail || defaultMessage;

    throw new Error(message);
  }

  return data;
}

// Register a new user
export async function registerUser(userData) {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      username: userData.username.trim(),
      email: userData.email.trim().toLowerCase(),
      password: userData.password,
      consent: userData.consent,
    }),
  });

  return handleResponse(response, "Registration failed.");
}

// Login existing user
export async function loginUser(username, password) {
  const formData = new URLSearchParams();

  formData.append("username", username.trim());
  formData.append("password", password);

  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: formData,
  });

  return handleResponse(response, "Login failed.");
}

// Get currently authenticated user
export async function getCurrentUser(token) {
  if (!token) {
    throw new Error("Authentication token is missing.");
  }

  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  return handleResponse(
    response,
    "Unable to fetch user profile."
  );
}

// Update currently authenticated user's profile
export async function updateUserProfile(profileData, token) {
  if (!token) {
    throw new Error("Authentication token is missing.");
  }

  const response = await fetch(`${API_BASE_URL}/users/me`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      username: profileData.username.trim(),
      email: profileData.email.trim().toLowerCase(),
    }),
  });

  return handleResponse(
    response,
    "Unable to update user profile."
  );
}
