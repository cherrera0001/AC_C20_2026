// FIXTURE SINTÉTICO C4A (M5): no es infraestructura ni código real; solo para pruebas de detectores.
public class Negativo {
    void run(javax.servlet.http.HttpServletRequest request, java.sql.Connection c) throws Exception {
        java.sql.PreparedStatement ps = c.prepareStatement("SELECT * FROM users WHERE id = ?");
        ps.setString(1, request.getParameter("id"));
        new ProcessBuilder("ping", "-c", "1", "localhost").start();
        // Runtime.getRuntime().exec("ping " + request.getParameter("host"));
    }
}
