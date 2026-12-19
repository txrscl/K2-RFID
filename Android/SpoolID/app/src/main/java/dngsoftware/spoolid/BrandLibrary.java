package dngsoftware.spoolid;

import android.content.Context;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Multi-brand filament library (assets/brand_library.json, built by tools/build_brand_library.py).
 *
 * Each library filament names "template" filaments from the printer's own database (normally the
 * matching Generic one). Adding a library filament copies the template's print settings and
 * replaces its ID, brand and name, so the printer gets a proper profile for e.g. "SUNLU PLA+ 2.0".
 */
public class BrandLibrary {

    public static final String ASSET = "brand_library.json";

    /** Result of an import: counts plus the names that had no template on this printer. */
    public static class Result {
        public int added, updated;
        public final List<String> noProfile = new ArrayList<>();
    }

    public static JSONArray load(Context context) throws Exception {
        try (InputStream is = context.getAssets().open(ASSET)) {
            ByteArrayOutputStream bos = new ByteArrayOutputStream();
            byte[] buf = new byte[8192];
            int n;
            while ((n = is.read(buf)) > 0) bos.write(buf, 0, n);
            return new JSONObject(bos.toString(StandardCharsets.UTF_8.name())).getJSONArray("filaments");
        }
    }

    /** Brand name -> number of filaments, in library order. */
    public static Map<String, Integer> brandCounts(JSONArray lib) throws Exception {
        Map<String, Integer> out = new LinkedHashMap<>();
        for (int i = 0; i < lib.length(); i++) {
            String b = lib.getJSONObject(i).getString("brand");
            Integer c = out.get(b);
            out.put(b, c == null ? 1 : c + 1);
        }
        return out;
    }

    /**
     * Builds a printer-database entry for a library filament from a template entry
     * (both in the format of material_database.json "list" items).
     */
    public static JSONObject buildEntry(JSONObject template, JSONObject libItem) throws Exception {
        JSONObject entry = new JSONObject(template.toString()); // deep copy
        JSONObject base = entry.getJSONObject("base");
        String brand = libItem.getString("brand");
        base.put("id", libItem.getString("id"));
        base.put("brand", brand);
        base.put("name", libItem.getString("name"));
        JSONArray colors = libItem.optJSONArray("colors");
        if (colors != null && colors.length() > 0) {
            base.put("colors", new JSONArray().put("#" + colors.getJSONArray(0).getString(1).toLowerCase()));
        }
        JSONObject kv = entry.optJSONObject("kvParam");
        if (kv != null) {
            kv.put("filament_vendor", brand);
        }
        return entry;
    }

    /** First template ID from the library item that exists in this printer's database, or null. */
    static Filament findTemplate(MatDB db, JSONObject libItem) throws Exception {
        JSONArray t = libItem.getJSONArray("templates");
        for (int i = 0; i < t.length(); i++) {
            Filament f = db.getFilamentById(t.getString(i));
            if (f != null) return f;
        }
        return null;
    }

    /**
     * Adds (or refreshes) every library filament of the chosen brands in the printer's app database.
     * Filaments already in the database with the same ID are updated in place, so re-importing after
     * a library update is safe. Run this off the main thread.
     */
    public static Result importBrands(Context context, MatDB db, Set<String> brands) throws Exception {
        Result r = new Result();
        JSONArray lib = load(context);
        for (int i = 0; i < lib.length(); i++) {
            JSONObject item = lib.getJSONObject(i);
            if (!brands.contains(item.getString("brand"))) continue;
            Filament template = findTemplate(db, item);
            if (template == null) {
                r.noProfile.add(item.getString("brand") + " " + item.getString("name"));
                continue;
            }
            JSONObject entry = buildEntry(new JSONObject(template.filamentParam), item);
            Filament existing = db.getFilamentById(item.getString("id"));
            Filament f = new Filament();
            f.filamentID = item.getString("id");
            f.filamentName = item.getString("name");
            f.filamentVendor = item.getString("brand");
            f.filamentParam = entry.toString();
            if (existing != null) {
                f.dbKey = existing.dbKey;
                f.position = existing.position;
                db.updateItem(f);
                r.updated++;
            } else {
                f.position = db.getItemCount();
                db.addItem(f);
                r.added++;
            }
        }
        return r;
    }
}
