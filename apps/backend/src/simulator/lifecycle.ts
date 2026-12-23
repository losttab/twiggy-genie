// Catch up on reads using database time, independent of process uptime.
export const stages = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"];
export function transitions(status: string, elapsedSeconds: number) {
  const current = stages.indexOf(status);
  if (current < 0) return [];
  return stages.slice(current + 1, 1 + Math.min(4, Math.floor(Math.max(0, elapsedSeconds) / 60)));
}
