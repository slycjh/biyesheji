const API_BASE = (import.meta.env.VITE_API_BASE || "http://127.0.0.1:8002/api").replace(/\/+$/, "");

function authHeaders(token) {
  return token ? { Authorization: `Token ${token}` } : {};
}

async function request(path, method = "GET", token = "", body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token)
    },
    body: body ? JSON.stringify(body) : undefined
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "请求失败");
  }
  return data;
}

async function uploadFile(path, token, file) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: authHeaders(token),
    body: formData
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || "上传失败");
  }
  return data;
}

export const api = {
  register: (payload) => request("/auth/register/", "POST", "", payload),
  login: (payload) => request("/auth/login/", "POST", "", payload),
  me: (token) => request("/auth/me/", "GET", token),
  listJobs: (token) => request("/jobs/", "GET", token),
  createJob: (token, payload) => request("/jobs/", "POST", token, payload),
  deleteJob: (token, jobId) => request(`/jobs/${jobId}/`, "DELETE", token),
  updateJob: (token, jobId, payload) => request(`/jobs/${jobId}/`, "PATCH", token, payload),
  listResumes: (token) => request("/resumes/", "GET", token),
  createResume: (token, payload) => request("/resumes/", "POST", token, payload),
  deleteResume: (token, resumeId) => request(`/resumes/${resumeId}/`, "DELETE", token),
  updateResume: (token, resumeId, payload) => request(`/resumes/${resumeId}/`, "PATCH", token, payload),
  uploadResume: (token, file) => uploadFile("/resumes/upload/", token, file),
  match: (token, payload) => request("/match/", "POST", token, payload),
  matchAll: (token, payload) => request("/match-all/", "POST", token, payload),
  listMatches: (token) => request("/matches/", "GET", token),
  deleteMatch: (token, matchId) => request(`/matches/${matchId}/`, "DELETE", token),
  inviteMatch: (token, matchId) => request(`/matches/${matchId}/invite/`, "POST", token),
  startInterview: (token, payload) => request("/interviews/start/", "POST", token, payload),
  chatInterview: (token, sessionId, payload) => request(`/interviews/${sessionId}/chat/`, "POST", token, payload),
  listInterviews: (token) => request("/interviews/", "GET", token),
  deleteInterview: (token, sessionId) => request(`/interviews/${sessionId}/`, "DELETE", token)
};
