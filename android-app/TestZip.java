import java.io.InputStream;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.Enumeration;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

public class TestZip {
    public static void main(String[] args) throws Exception {
        String apk = args[0];
        try (ZipFile z = new ZipFile(apk)) {
            int n = 0;
            ZipEntry main = null;
            for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                ZipEntry en = e.nextElement();
                n++;
                if ("assets/site/index.html".equals(en.getName())) main = en;
            }
            System.out.println("entries=" + n + " index=" + (main != null));

            String[] probes = {
                "assets/site/剧情/主线.html",
                "assets/site/剧情/支线.html",
                "assets/site/干员/index.html",
                "assets/site/密录/index.html",
                "assets/site/敌人/index.html",
                "assets/site/关卡/index.html",
                "assets/site/活动/index.html",
                "assets/site/全剧情文本.txt"
            };
            for (String p : probes) {
                ZipEntry en = z.getEntry(p);
                System.out.println((en == null ? "MISS " : "OK   ") + p + (en == null ? "" : " (" + en.getSize() + "B)"));
            }

            // mimic the app: encoded URL path -> URLDecoder -> zip lookup
            String encoded = java.net.URI.create("https://akni.local/" + java.net.URLEncoder.encode("剧情/主线.html", "UTF-8")).getRawPath();
            String decoded = URLDecoder.decode(encoded.replace("+", "%2B"), "UTF-8");
            String entry = ("assets/site" + decoded);
            ZipEntry en = z.getEntry(entry);
            System.out.println("decoded path=" + decoded + " entry=" + (en != null));
            if (en != null) {
                try (InputStream in = z.getInputStream(en)) {
                    byte[] buf = new byte[4000];
                    int r = in.read(buf);
                    String head = new String(buf, 0, Math.max(r, 0), StandardCharsets.UTF_8);
                    System.out.println("head has <!DOCTYPE=" + head.contains("<!DOCTYPE") + " title=" + head.contains("<title>"));
                }
            }

            // a webp image
            ZipEntry img = null;
            for (Enumeration<? extends ZipEntry> e = z.entries(); e.hasMoreElements(); ) {
                ZipEntry x = e.nextElement();
                if (x.getName().endsWith(".webp")) { img = x; break; }
            }
            System.out.println("image=" + (img == null ? "MISS" : img.getName() + " " + img.getSize() + "B comp=" + img.getCompressedSize()));
        }
    }
}
