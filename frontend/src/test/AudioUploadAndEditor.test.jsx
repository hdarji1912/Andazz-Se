import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import AudioUploader from "../components/AudioUploader";
import IngredientEditor from "../components/IngredientEditor";
import { validateAudioFile } from "../utils/audio";

describe("Audio upload validation & IngredientEditor", () => {
  it("validates supported and unsupported audio formats", () => {
    const validWav = new File(["RIFF"], "recipe.wav", { type: "audio/wav" });
    expect(validateAudioFile(validWav).valid).toBe(true);

    const invalidPdf = new File(["%PDF"], "recipe.pdf", { type: "application/pdf" });
    const badRes = validateAudioFile(invalidPdf);
    expect(badRes.valid).toBe(false);
    expect(badRes.error).toMatch(/not supported/i);

    const emptyWav = new File([], "empty.wav", { type: "audio/wav" });
    expect(validateAudioFile(emptyWav).valid).toBe(false);
  });

  it("shows validation error in AudioUploader when invalid file is uploaded", () => {
    render(
      <MemoryRouter>
        <AudioUploader />
      </MemoryRouter>
    );

    const input = document.querySelector('input[type="file"]');
    const badFile = new File(["hello"], "notes.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [badFile] } });

    expect(screen.getByRole("alert")).toHaveTextContent(/not supported/i);
  });

  it("allows editing and adding ingredients in IngredientEditor", () => {
    const handleChange = vi.fn();
    const initial = [
      {
        name: "Turmeric",
        quantity: null,
        unit: null,
        status: "not_specified",
        original_phrase: "thodu haldar",
        needs_confirmation: true,
      },
    ];

    render(<IngredientEditor ingredients={initial} onChange={handleChange} />);

    const qtyInput = screen.getByPlaceholderText("e.g., 2");
    fireEvent.change(qtyInput, { target: { value: "0.5" } });

    expect(handleChange).toHaveBeenCalledTimes(1);
    const updatedList = handleChange.mock.calls[0][0];
    expect(updatedList[0].quantity).toBe("0.5");
    expect(updatedList[0].status).toBe("explicit");
    expect(updatedList[0].needs_confirmation).toBe(false);

    fireEvent.click(screen.getByText("Add Ingredient"));
    expect(handleChange).toHaveBeenCalledTimes(2);
    expect(handleChange.mock.calls[1][0]).toHaveLength(2);
  });
});
