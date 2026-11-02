// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
import java.io.ObjectInputStream;
import javax.net.ssl.X509TrustManager;

public class Positivo {
    void run(javax.servlet.http.HttpServletRequest request, java.sql.Statement st) throws Exception {
        st.executeQuery("SELECT * FROM users WHERE id = " + request.getParameter("id"));
        Runtime.getRuntime().exec("ping " + request.getParameter("host"));
        ObjectInputStream in = new ObjectInputStream(request.getInputStream());
        Object o = in.readObject();
    }

    X509TrustManager confiarEnTodo = new X509TrustManager() {
        public void checkServerTrusted(java.security.cert.X509Certificate[] c, String a) { }
        public void checkClientTrusted(java.security.cert.X509Certificate[] c, String a) { }
        public java.security.cert.X509Certificate[] getAcceptedIssuers() { return null; }
    };
}
