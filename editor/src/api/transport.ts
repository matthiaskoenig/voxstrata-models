// JSON-RPC 2.0 transports of the composition service: HTTP to
// `python -m voxstrata_models.compose serve`, or postMessage to a host page
// (the webview of voxstrata Studio).

export class RpcError extends Error {
  constructor(
    readonly code: number,
    message: string,
    readonly data?: unknown,
  ) {
    super(message);
    this.name = "RpcError";
  }
}

export interface Transport {
  call<T>(method: string, params?: Record<string, unknown>): Promise<T>;
}

interface Response {
  jsonrpc: "2.0";
  id: number | null;
  result?: unknown;
  error?: { code: number; message: string; data?: unknown };
}

function settle<T>(response: Response): T {
  if (response.error) {
    throw new RpcError(response.error.code, response.error.message, response.error.data);
  }
  return response.result as T;
}

export class HttpTransport implements Transport {
  private next = 1;

  constructor(
    private readonly url = "rpc",
    private readonly fetcher: typeof fetch = (...args) => fetch(...args),
  ) {}

  async call<T>(method: string, params: Record<string, unknown> = {}): Promise<T> {
    const id = this.next++;
    const reply = await this.fetcher(this.url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id, method, params }),
    });
    if (!reply.ok) {
      throw new RpcError(-32000, `The service answered ${reply.status} ${reply.statusText}.`);
    }
    return settle<T>((await reply.json()) as Response);
  }
}

export class PostMessageTransport implements Transport {
  private next = 1;
  private readonly pending = new Map<
    number,
    { resolve: (value: unknown) => void; reject: (error: unknown) => void }
  >();

  constructor(
    private readonly target: Window,
    private readonly origin: string,
    source: Window = window,
  ) {
    source.addEventListener("message", (event: MessageEvent) => {
      if (this.origin !== "*" && event.origin !== this.origin) return;
      const response = event.data as Response;
      if (response?.jsonrpc !== "2.0" || typeof response.id !== "number") return;
      const waiting = this.pending.get(response.id);
      if (!waiting) return;
      this.pending.delete(response.id);
      try {
        waiting.resolve(settle(response));
      } catch (error) {
        waiting.reject(error);
      }
    });
  }

  call<T>(method: string, params: Record<string, unknown> = {}): Promise<T> {
    const id = this.next++;
    return new Promise<T>((resolve, reject) => {
      this.pending.set(id, { resolve: resolve as (value: unknown) => void, reject });
      this.target.postMessage({ jsonrpc: "2.0", id, method, params }, this.origin);
    });
  }
}

/** Get the transport of the page: `?host=<origin>` talks to the parent window. */
export function defaultTransport(location: Location = window.location): Transport {
  const host = new URLSearchParams(location.search).get("host");
  if (host && window.parent !== window) {
    return new PostMessageTransport(window.parent, host);
  }
  return new HttpTransport();
}
