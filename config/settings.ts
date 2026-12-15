const getBaseUrl = (): string => {
  const value = process.env.BASE_URL?.trim();
  if (!value) throw new Error('Set BASE_URL to the running FARM API, e.g. http://127.0.0.1:8000.');

  const url = URL.parse(value);
  if (!url || !['http:', 'https:'].includes(url.protocol) ||
      url.username || url.password || url.search || url.hash) {
    throw new Error('BASE_URL must be an HTTP(S) URL without credentials, a query, or a fragment.');
  }

  url.pathname = url.pathname.replace(/\/+$/, '') + '/';
  return url.href;
};

export const settings = {
  baseURL: getBaseUrl(),
  isCI: Boolean(process.env.CI),
  expectedTaskId: process.env.FARM_EXPECTED_TASK_ID?.trim() || undefined,
};
