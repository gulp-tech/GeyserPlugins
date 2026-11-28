package ru.voidpe.bedrocklab;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.NetworkInterface;
import java.net.URL;
import java.net.URLConnection;
import java.net.URLStreamHandler;
import java.nio.charset.StandardCharsets;
import java.security.cert.Certificate;
import javax.net.ssl.HttpsURLConnection;

/** CI ONLY: supply fake discovery metadata for unsigned test logins without network access.
 * Does not modify PNX classes; never install or use this agent on a real server. */
public final class OfflineDiscoveryAgent {
    public static void premain(String options) throws Exception {
        var interfaces = NetworkInterface.getNetworkInterfaces();
        while (interfaces.hasMoreElements()) {
            var iface = interfaces.nextElement();
            if (iface.isUp() && !iface.isLoopback()) throw new IllegalStateException("BedrockLab agent requires loopback-only network namespace");
        }
        URL.setURLStreamHandlerFactory(protocol -> "https".equals(protocol) ? new URLStreamHandler() {
            @Override protected URLConnection openConnection(URL url) throws IOException {
                String body;
                if (url.toString().equals("https://client.discovery.minecraft-services.net/api/v1.0/discovery/MinecraftPE/builds/1.0.0.0")) {
                    body = "{\"result\":{\"serviceEnvironments\":{\"auth\":{\"prod\":{\"serviceUri\":\"https://offline.invalid\"}}}}}";
                } else if (url.toString().equals("https://offline.invalid/.well-known/openid-configuration")) {
                    body = "{\"issuer\":\"https://offline.invalid\",\"jwks_uri\":\"https://offline.invalid/keys\"}";
                } else {
                    throw new IOException("BedrockLab forbids HTTPS: " + url.getHost());
                }
                return new StubConnection(url, body);
            }
        } : null);
        System.out.println("BEDROCK_LAB_OFFLINE_DISCOVERY_STUB_ACTIVE (TEST ONLY)");
    }
    private static final class StubConnection extends HttpsURLConnection {
        private final byte[] body;
        StubConnection(URL url, String body) { super(url); this.body = body.getBytes(StandardCharsets.UTF_8); }
        @Override public void connect() { connected = true; }
        @Override public void disconnect() { connected = false; }
        @Override public boolean usingProxy() { return false; }
        @Override public int getResponseCode() { return 200; }
        @Override public InputStream getInputStream() { return new ByteArrayInputStream(body); }
        @Override public String getCipherSuite() { return "test-only"; }
        @Override public Certificate[] getLocalCertificates() { return null; }
        @Override public Certificate[] getServerCertificates() { return null; }
    }
}
