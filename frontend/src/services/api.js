import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
const DEFAULT_OWNER_ID = import.meta.env.VITE_DEFAULT_OWNER_ID || "family-kitchen";

export function getActiveOwnerId() {
  try {
    return window.localStorage.getItem("andaaz_owner_id") || DEFAULT_OWNER_ID;
  } catch {
    return DEFAULT_OWNER_ID;
  }
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 20000,
});

function extractApiError(error, fallbackMessage) {
  const serverErr = error?.response?.data?.error;
  if (serverErr?.message) {
    return new Error(serverErr.message);
  }
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") {
    return new Error(detail);
  }
  if (detail?.message) {
    return new Error(detail.message);
  }
  if (error?.message) {
    return new Error(error.message);
  }
  return new Error(fallbackMessage);
}

export async function checkHealth() {
  try {
    const res = await apiClient.get("/health");
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Backend health check failed.");
  }
}

export async function requestUploadUrl({
  filename,
  contentType,
  fileSizeBytes,
  language,
  ownerId = getActiveOwnerId(),
}) {
  try {
    const res = await apiClient.post("/upload-url", {
      filename,
      content_type: contentType,
      file_size_bytes: fileSizeBytes,
      language,
      owner_id: ownerId,
    });
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not prepare audio upload.");
  }
}

export async function uploadAudioToS3(uploadUrl, fileOrBlob, contentType, onProgress) {
  try {
    await axios.put(uploadUrl, fileOrBlob, {
      headers: {
        "Content-Type": contentType,
      },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
  } catch (err) {
    throw extractApiError(err, "Failed uploading audio to storage.");
  }
}

export async function startRecipeProcessing({
  recipeId,
  s3Key,
  language,
  ownerId = getActiveOwnerId(),
}) {
  try {
    const res = await apiClient.post("/recipes/process", {
      recipe_id: recipeId,
      s3_key: s3Key,
      language,
      owner_id: ownerId,
    });
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not start recipe processing.");
  }
}

export async function getProcessingStatus(recipeId) {
  try {
    const res = await apiClient.get(`/recipes/${recipeId}/status`);
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not fetch processing status.");
  }
}

export async function listRecipes(ownerId = getActiveOwnerId()) {
  try {
    const res = await apiClient.get("/recipes", {
      params: { owner_id: ownerId },
    });
    return res.data.data || [];
  } catch (err) {
    throw extractApiError(err, "Could not load saved recipes.");
  }
}

export async function getRecipe(recipeId) {
  try {
    const res = await apiClient.get(`/recipes/${recipeId}`);
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not load recipe details.");
  }
}

export async function updateRecipe(recipeId, updates) {
  try {
    const res = await apiClient.put(`/recipes/${recipeId}`, updates);
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not save recipe changes.");
  }
}

export async function deleteRecipe(recipeId) {
  try {
    const res = await apiClient.delete(`/recipes/${recipeId}`);
    return res.data.data;
  } catch (err) {
    throw extractApiError(err, "Could not delete recipe.");
  }
}
