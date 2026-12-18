export function route(hash: string) {
  const page = hash.slice(1);
  return /^(?:[0-3]|[a-f0-9]{48})$/.test(page) ? page : "0";
}
export function delayFor(status: string, previous: number) {
  return ["queued", "running"].includes(status)
    ? Math.min(4000, previous * 1.6)
    : null;
}
