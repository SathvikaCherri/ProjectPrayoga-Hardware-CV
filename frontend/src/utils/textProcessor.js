
export function normalizeRecognizedText(text) {
  if (!text || typeof text !== "string") {
    return "";
  }

  let result = text
    .replace(/\s+/g, " ")
    .replace(/\s+([,.!?;:])/g, "$1")
    .replace(/([,.!?;:])([^\s])/g, "$1 $2")
    .trim();

  if (!result) return "";

  // Capitalize the beginning of the sentence.
  result = result.charAt(0).toUpperCase() + result.slice(1);

  // Add ending punctuation if the decoder did not provide it.
  if (!/[.!?]$/.test(result)) {
    result += ".";
  }

  return result;
}
