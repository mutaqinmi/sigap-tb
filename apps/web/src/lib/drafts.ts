// Unsent forms kept while the app stays open. They hold patient and health data, so they are
// never written to the browser storage of a shared device. Only use this in the browser.
const drafts = new Map<string, unknown>();

export const saveDraft = <T>(key: string, value: T) => void drafts.set(key, value);
export const readDraft = <T>(key: string) => drafts.get(key) as T | undefined;
export const dropDraft = (key: string) => void drafts.delete(key);
