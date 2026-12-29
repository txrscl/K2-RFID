package dngsoftware.spoolid;

import java.util.Locale;

/** The 6-digit serial on a Creality tag, which this app uses for the Spoolman spool ID. */
final class SpoolSerial {

    private SpoolSerial() {
    }

    /** "42" -> "000042": the tag always holds 6 digits. */
    static String pad(String digits) {
        String d = digits == null ? "" : digits.replaceAll("[^0-9]", "");
        if (d.isEmpty()) return "";
        if (d.length() > 6) d = d.substring(d.length() - 6);
        return String.format(Locale.US, "%6s", d).replace(' ', '0');
    }

    /** True for a padded serial that can be a Spoolman ID (they start at 1). */
    static boolean isValid(String serial) {
        return serial != null && serial.matches("[0-9]{6}") && !serial.equals("000000");
    }
}
