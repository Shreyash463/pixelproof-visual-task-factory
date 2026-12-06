import type {
  EvaluateOneResponse,
  FailuresResponse,
  GenerateTaskRequest,
  GenerateTaskResponse,
  MetaResponse,
  SummaryResponse,
  TaskDetailResponse,
  TaskListResponse,
} from "../types/api";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const parsed = (await res.json()) as { detail?: string };
      if (parsed.detail) {
        detail = parsed.detail;
      }
    } catch {
      // Ignore non-JSON error payload
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export interface TaskFilterParams {
  split?: string;
  chart_type?: string;
  question_type?: string;
  difficulty?: string;
  challenge?: string;
  q?: string;
  limit?: number;
  offset?: number;
}

export const apiClient = {
  getMeta: () => fetchJson<MetaResponse>("/api/meta"),

  listTasks: (params: TaskFilterParams = {}) => {
    const qs = new URLSearchParams();
    if (params.split) qs.set("split", params.split);
    if (params.chart_type) qs.set("chart_type", params.chart_type);
    if (params.question_type) qs.set("question_type", params.question_type);
    if (params.difficulty) qs.set("difficulty", params.difficulty);
    if (params.challenge) qs.set("challenge", params.challenge);
    if (params.q) qs.set("q", params.q);
    if (params.limit !== undefined) qs.set("limit", String(params.limit));
    if (params.offset !== undefined) qs.set("offset", String(params.offset));
    const query = qs.toString();
    return fetchJson<TaskListResponse>(`/api/tasks${query ? `?${query}` : ""}`);
  },

  getTaskDetail: (taskId: string) =>
    fetchJson<TaskDetailResponse>(`/api/tasks/${encodeURIComponent(taskId)}`),

  getSummary: () => fetchJson<SummaryResponse>("/api/results/summary"),

  getFailures: (
    model?: string,
    limit = 18,
    split?: string,
    questionType?: string,
    offset = 0
  ) => {
    const qs = new URLSearchParams({ limit: String(limit) });
    if (offset > 0) qs.set("offset", String(offset));
    if (model) qs.set("model", model);
    if (split) qs.set("split", split);
    if (questionType) qs.set("question_type", questionType);
    return fetchJson<FailuresResponse>(`/api/results/failures?${qs.toString()}`);
  },

  generateTask: (payload: GenerateTaskRequest, signal?: AbortSignal) =>
    fetchJson<GenerateTaskResponse>("/api/generate", {
      method: "POST",
      body: JSON.stringify(payload),
      signal,
    }),

  evaluateOne: (taskId: string, model?: string) =>
    fetchJson<EvaluateOneResponse>("/api/evaluate-one", {
      method: "POST",
      body: JSON.stringify({ task_id: taskId, model }),
    }),
};
