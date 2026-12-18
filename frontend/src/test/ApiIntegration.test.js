import { describe, expect, it, vi, beforeEach } from "vitest";
import {
  apiClient,
  requestUploadUrl,
  startRecipeProcessing,
  getRecipe,
  updateRecipe,
} from "../services/api";

describe("API service integration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("calls /upload-url, /recipes/process, GET /recipes/:id, and PUT /recipes/:id with consistent payloads", async () => {
    const postSpy = vi.spyOn(apiClient, "post");
    const getSpy = vi.spyOn(apiClient, "get");
    const putSpy = vi.spyOn(apiClient, "put");

    postSpy.mockResolvedValueOnce({
      data: {
        success: true,
        data: {
          recipe_id: "abc123",
          upload_url: "https://s3.example/presigned",
          s3_key: "uploads/family-kitchen/abc123.wav",
        },
      },
    });

    const uploadData = await requestUploadUrl({
      filename: "thepla.wav",
      contentType: "audio/wav",
      fileSizeBytes: 2048,
      language: "gu-IN",
    });
    expect(uploadData.recipe_id).toBe("abc123");
    expect(postSpy).toHaveBeenCalledWith("/upload-url", expect.objectContaining({ language: "gu-IN" }));

    postSpy.mockResolvedValueOnce({
      data: { success: true, data: { recipe_id: "abc123", status: "UPLOADED" } },
    });
    const procData = await startRecipeProcessing({
      recipeId: "abc123",
      s3Key: uploadData.s3_key,
      language: "gu-IN",
    });
    expect(procData.status).toBe("UPLOADED");

    getSpy.mockResolvedValueOnce({
      data: { success: true, data: { recipe_id: "abc123", title: "Gujarati Thepla" } },
    });
    const recipe = await getRecipe("abc123");
    expect(recipe.title).toBe("Gujarati Thepla");

    putSpy.mockResolvedValueOnce({
      data: { success: true, data: { recipe_id: "abc123", title: "Nani's Thepla" } },
    });
    const updated = await updateRecipe("abc123", { title: "Nani's Thepla" });
    expect(updated.title).toBe("Nani's Thepla");
  });
});
