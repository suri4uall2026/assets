export { PIIGuard, Vault, type MaskResult, type PIIGuardOptions } from "./guard.js";
export { detect, ALL_TYPES, type Entity } from "./rules.js";
export { StreamUnmasker } from "./stream.js";
export { guardedChat, guardedChatStream, type GuardedChatOptions } from "./chat.js";
export * as validators from "./validators.js";

export const VERSION = "0.4.0";
