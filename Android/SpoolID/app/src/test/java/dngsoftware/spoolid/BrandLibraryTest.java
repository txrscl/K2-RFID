package dngsoftware.spoolid;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.HashSet;
import java.util.Set;

/** Checks the bundled brand library (assets/brand_library.json) and how entries are built. */
public class BrandLibraryTest {

    private static JSONArray library() throws Exception {
        String json = new String(Files.readAllBytes(Paths.get("src/main/assets/brand_library.json")), StandardCharsets.UTF_8);
        return new JSONObject(json).getJSONArray("filaments");
    }

    @Test
    public void idsAreUniqueFiveCharXIds() throws Exception {
        JSONArray lib = library();
        assertTrue(lib.length() > 0);
        Set<String> seen = new HashSet<>();
        for (int i = 0; i < lib.length(); i++) {
            JSONObject f = lib.getJSONObject(i);
            String id = f.getString("id");
            assertEquals("ID length " + id, 5, id.length());   // the tag has room for exactly 5
            assertTrue("X prefix " + id, id.startsWith("X"));   // keeps clear of Creality's IDs
            assertTrue("duplicate " + id, seen.add(id));
            assertTrue("templates " + id, f.getJSONArray("templates").length() > 0);
            assertFalse(f.getString("brand").isEmpty());
            assertFalse(f.getString("name").isEmpty());
        }
    }

    @Test
    public void buildEntryCopiesTemplateAndRenames() throws Exception {
        JSONObject template = new JSONObject("{\"engineVersion\":\"3.0.0\",\"printerIntName\":\"F008\","
                + "\"base\":{\"id\":\"00001\",\"brand\":\"Generic\",\"name\":\"Generic PLA\",\"meterialType\":\"PLA\","
                + "\"colors\":[\"#ffffff\"],\"minTemp\":190,\"maxTemp\":240},"
                + "\"kvParam\":{\"filament_vendor\":\"Generic\",\"filament_type\":\"PLA\",\"nozzle_temperature\":\"220\"}}");
        JSONObject item = new JSONObject("{\"id\":\"XS001\",\"brand\":\"SUNLU\",\"name\":\"PLA+ 2.0\","
                + "\"type\":\"PLA+\",\"templates\":[\"00001\"],\"colors\":[[\"Black\",\"1A1A1A\"]]}");

        JSONObject e = BrandLibrary.buildEntry(template, item);
        JSONObject base = e.getJSONObject("base");
        assertEquals("XS001", base.getString("id"));
        assertEquals("SUNLU", base.getString("brand"));
        assertEquals("PLA+ 2.0", base.getString("name"));
        assertEquals("PLA", base.getString("meterialType"));        // type comes from the printer's profile
        assertEquals("#1a1a1a", base.getJSONArray("colors").getString(0));
        assertEquals(190, base.getInt("minTemp"));
        assertEquals("SUNLU", e.getJSONObject("kvParam").getString("filament_vendor"));
        assertEquals("220", e.getJSONObject("kvParam").getString("nozzle_temperature"));
        assertEquals("F008", e.getString("printerIntName"));
        // The template itself is not changed.
        assertEquals("00001", template.getJSONObject("base").getString("id"));
        assertEquals("Generic", template.getJSONObject("kvParam").getString("filament_vendor"));
    }
}
