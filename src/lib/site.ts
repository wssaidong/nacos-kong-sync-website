// import.meta.env.BASE_URL is '/nacos-kong-sync-website' (no trailing slash).
export const BASE = import.meta.env.BASE_URL.replace(/\/+$/, '');

export const url = (path: string): string => `${BASE}${path}`;
