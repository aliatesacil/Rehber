package org.rehber.bileklik;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URI;
import java.security.GeneralSecurityException;
import java.security.cert.CertPathValidatorException;
import java.security.cert.CertificateException;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLException;
import javax.net.ssl.SSLPeerUnverifiedException;
import javax.net.ssl.SSLSocketFactory;

/**
 * The app's only network code: one HTTPS POST to the user's own REHBER server (the address stored
 * in {@link ServerVault}, checked by {@link ServerVault#checkBaseUrl}). Shared by {@link ManageApi}
 * (§4.15 management) and {@link AgentApi} (§4.1 assistant). Pure Java behind {@link Transport}, so
 * tests use a fake; {@link HttpsTransport} is the phone's implementation.
 *
 * <p>Rules: https only, platform trust (system roots + ISRG Root X1 through the network security
 * config) or, for a self-signed server, only the pinned root ({@link PinnedTrust}); no redirects,
 * no caches, replies of at most {@link #MAX_REPLY_BYTES}. Nothing here logs a header or a body.
 */
final class HttpsClient {
  static final int CONNECT_TIMEOUT_MS = 8_000;
  static final int MAX_REPLY_BYTES = 512 * 1024;

  /** One HTTPS POST. Implementations follow no redirects and wait at most {@code readTimeoutMs}. */
  interface Transport {
    Reply post(String url, Map<String, String> headers, byte[] body, int readTimeoutMs)
        throws IOException;
  }

  static final class Reply {
    final int code;
    final byte[] body;
    /** The {@code Retry-After} header (seconds) or null. */
    final String retryAfter;

    Reply(int code, byte[] body) {
      this(code, body, null);
    }

    Reply(int code, byte[] body, String retryAfter) {
      this.code = code;
      this.body = body == null ? new byte[0] : body;
      this.retryAfter = retryAfter;
    }
  }

  /** What would go on the wire; built separately so tests can check it. */
  static final class Request {
    final String url;
    final Map<String, String> headers;
    final byte[] body;

    Request(String url, Map<String, String> headers, byte[] body) {
      this.url = url;
      this.headers = headers;
      this.body = body;
    }
  }

  /** Thrown by the transport when a reply exceeds {@link #MAX_REPLY_BYTES}. */
  static final class ReplyTooLarge extends IOException {
    ReplyTooLarge() {
      super("reply too large");
    }
  }

  /** 32 lowercase hex digits, what the server's {@code X-Request-Id} check accepts. */
  static String newRequestId(Random random) {
    byte[] b = new byte[16];
    random.nextBytes(b);
    StringBuilder s = new StringBuilder(32);
    for (byte x : b) s.append(String.format(Locale.ROOT, "%02x", x & 0xFF));
    return s.toString();
  }

  /**
   * Only a certificate that does not verify counts as a certificate problem: a handshake failure
   * caused by {@link CertificateException} / {@link CertPathValidatorException}, or a host name the
   * certificate does not cover ({@link SSLPeerUnverifiedException}). Other TLS errors (reset,
   * protocol, timeout during the handshake) are network errors.
   */
  static boolean isCertificateFailure(Throwable e) {
    if (e instanceof SSLPeerUnverifiedException) return true;
    if (!(e instanceof SSLException)) return false;
    Throwable c = e.getCause();
    for (int depth = 0; c != null && depth < 8; depth++, c = c.getCause())
      if (c instanceof CertificateException || c instanceof CertPathValidatorException) return true;
    return false;
  }

  /** The phone's transport for a stored server: a self-signed root becomes its only trust. */
  static Transport forServer(String rootCaPem) throws GeneralSecurityException {
    SSLSocketFactory pinned =
        rootCaPem != null && PinnedTrust.needsPin(rootCaPem) ? PinnedTrust.socketFactory(rootCaPem) : null;
    return new HttpsTransport(pinned);
  }

  /**
   * {@link HttpsURLConnection}: platform trust (system roots + ISRG Root X1 via the network
   * security config) or, for a self-signed server, only the pinned root ({@link PinnedTrust}).
   */
  static final class HttpsTransport implements Transport {
    private final SSLSocketFactory pinned;

    HttpsTransport(SSLSocketFactory pinned) {
      this.pinned = pinned;
    }

    @Override
    public Reply post(String url, Map<String, String> headers, byte[] body, int readTimeoutMs)
        throws IOException {
      URI u = URI.create(url);
      if (!"https".equals(u.getScheme())) throw new IOException("https required");
      HttpsURLConnection c = (HttpsURLConnection) u.toURL().openConnection();
      try {
        if (pinned != null) c.setSSLSocketFactory(pinned);
        c.setConnectTimeout(CONNECT_TIMEOUT_MS);
        c.setReadTimeout(readTimeoutMs);
        c.setInstanceFollowRedirects(false);
        c.setUseCaches(false);
        c.setDoOutput(true);
        c.setRequestMethod("POST");
        for (Map.Entry<String, String> h : headers.entrySet()) c.setRequestProperty(h.getKey(), h.getValue());
        c.setFixedLengthStreamingMode(body.length);
        try (OutputStream out = c.getOutputStream()) {
          out.write(body);
        }
        int code = c.getResponseCode();
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        byte[] data = in == null ? new byte[0] : readLimited(in);
        return new Reply(code, data, c.getHeaderField("Retry-After"));
      } finally {
        c.disconnect();
      }
    }

    private static byte[] readLimited(InputStream in) throws IOException {
      try (InputStream s = in) {
        ByteArrayOutputStream out = new ByteArrayOutputStream(4096);
        byte[] buf = new byte[4096];
        int n;
        while ((n = s.read(buf)) != -1) {
          if (out.size() + n > MAX_REPLY_BYTES) throw new ReplyTooLarge();
          out.write(buf, 0, n);
        }
        return out.toByteArray();
      }
    }
  }

  private HttpsClient() {}
}
