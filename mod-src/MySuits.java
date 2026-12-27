package com.redmemories.im3;

import android.app.Activity;
import android.app.Fragment;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipOutputStream;

/** Lets the player save a suit's artwork, paint on it and use the result, and writes mods.pak, which the game reads first. */
final class MySuits {
    private static final String TAG = "IM3";

    private MySuits() {
    }

    /** One suit per line: file name = name shown. */
    static List<String[]> suits(Activity activity) throws IOException {
        List<String[]> list = new ArrayList<>();
        try (BufferedReader in = new BufferedReader(new InputStreamReader(activity.getAssets().open("suits/suits.txt"), "UTF-8"))) {
            for (String line; (line = in.readLine()) != null; ) {
                if (line.contains("=")) {
                    list.add(line.split("=", 2));
                }
            }
        }
        return list;
    }

    private static File mine(Activity activity, String file) throws IOException {
        File folder = activity.getExternalFilesDir("suits");
        if (folder == null) {
            throw new IOException("storage unavailable");
        }
        return new File(folder, file + ".and");
    }

    static boolean hasArtwork(Activity activity, String file) throws IOException {
        return mine(activity, file).exists();
    }

    /** One of the four choices on a suit's page. */
    static void act(Activity activity, String file, String name, int choice) {
        try {
            if (choice == 0) {
                save(activity, file, name);
            } else if (choice == 1) {
                pick(activity, file);
            } else if (choice == 2) {
                use(activity, file, null);
                say(activity, "Tap APPLY, then look at the suit to see where each square is");
                Extras.suitChanged();
            } else if (mine(activity, file).delete()) {
                say(activity, name + " is back to its original look");
                Extras.suitChanged();
            }
        } catch (Exception e) {
            failed(activity, e);
        }
    }

    private static void save(Activity activity, String file, String name) throws IOException {
        String shown = "Iron Man suit - " + name + ".png";
        Bitmap picture = Bitmap.createScaledBitmap(asset(activity, "suits/" + file + ".png"), 1024, 1024, true);
        if (Build.VERSION.SDK_INT >= 29) {
            ContentValues v = new ContentValues();
            v.put("_display_name", shown);
            v.put("mime_type", "image/png");
            v.put("relative_path", "Download");
            ContentResolver r = activity.getContentResolver();
            Uri uri = r.insert(android.provider.MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            if (uri == null) {
                throw new IOException("Downloads is unavailable");
            }
            try (OutputStream out = r.openOutputStream(uri)) {
                picture.compress(Bitmap.CompressFormat.PNG, 100, out);
            }
            say(activity, "Saved to Downloads: " + shown);
        } else {
            File to = new File(activity.getExternalFilesDir(null), shown);
            try (OutputStream out = new FileOutputStream(to)) {
                picture.compress(Bitmap.CompressFormat.PNG, 100, out);
            }
            say(activity, "Saved: " + to);
        }
    }

    private static void pick(Activity activity, String file) {
        Picker picker = new Picker();
        Bundle b = new Bundle();
        b.putString("file", file);
        picker.setArguments(b);
        activity.getFragmentManager().beginTransaction().add(picker, "suit").commit();
    }

    /** Has to be public so that Android can restore it. */
    public static final class Picker extends Fragment {
        @Override
        public void onCreate(Bundle state) {
            super.onCreate(state);
            if (state == null) {
                try {
                    startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).setType("image/*").addCategory(Intent.CATEGORY_OPENABLE), 1);
                } catch (RuntimeException e) {
                    failed(getActivity(), e);
                }
            }
        }

        @Override
        public void onActivityResult(int request, int result, Intent data) {
            Activity activity = getActivity();
            if (result == Activity.RESULT_OK && data != null && data.getData() != null) {
                try {
                    use(activity, getArguments().getString("file"), data.getData());
                    say(activity, "Done. Tap APPLY to see it in the game");
                    Extras.suitChanged();
                } catch (Exception | OutOfMemoryError e) {
                    failed(activity, e);
                }
            }
            getFragmentManager().beginTransaction().remove(this).commitAllowingStateLoss();
        }
    }

    private static Bitmap load(Activity activity, Uri uri) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inJustDecodeBounds = true;
        try (InputStream in = activity.getContentResolver().openInputStream(uri)) {
            BitmapFactory.decodeStream(in, null, o);
        }
        if (o.outWidth <= 0) {
            throw new IOException("that file is not a picture");
        }
        if (Math.abs(o.outWidth - o.outHeight) > o.outHeight / 50) {
            throw new IOException("the picture must be square, like the saved artwork");
        }
        int most = o.outWidth;
        o = new BitmapFactory.Options();
        while (most / (o.inSampleSize = Math.max(1, o.inSampleSize)) > 2048) {
            o.inSampleSize *= 2;
        }
        Bitmap picture;
        try (InputStream in = activity.getContentResolver().openInputStream(uri)) {
            picture = BitmapFactory.decodeStream(in, null, o);
        }
        if (picture == null) {
            throw new IOException("that file is not a picture");
        }
        return picture;
    }

    /** Lays the picture (null: square names) over the original artwork, so a see-through picture with only a decal works too. */
    private static void use(Activity activity, String file, Uri uri) throws IOException {
        boolean markings = file.endsWith("_tu");
        Bitmap picture = uri == null ? asset(activity, "suits/grid.png") : load(activity, uri);
        Bitmap original = asset(activity, "suits/" + file + ".png"), glow = null;
        try {
            glow = asset(activity, "suits/" + file + "_a.png");
        } catch (IOException e) {
            // this suit has no glowing spots
        }
        int size = Math.max(original.getWidth(), picture.getWidth() >= 1000 ? 1024 : 512);
        Paint smooth = new Paint(Paint.FILTER_BITMAP_FLAG);
        android.graphics.Rect all = new android.graphics.Rect(0, 0, size, size);
        Bitmap sheet = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
        Canvas canvas = new Canvas(sheet);
        if (!markings) {
            canvas.drawBitmap(original, null, all, smooth);
        }
        canvas.drawBitmap(picture, null, all, smooth);
        int[] colour = new int[size * size], light = null;
        sheet.getPixels(colour, 0, size, 0, 0, size, size);
        if (glow != null) {
            light = new int[size * size];
            Bitmap.createScaledBitmap(glow, size, size, true).getPixels(light, 0, size, 0, 0, size, size);
        }
        byte[] end = "\0\0\0\0\0\0\0\0TRUEVISION-XFILE.\0".getBytes("US-ASCII");       // the game recognises the format by this
        byte[] tga = new byte[18 + size * size * 4 + end.length];
        System.arraycopy(end, 0, tga, tga.length - end.length, end.length);
        tga[2] = 2;
        tga[12] = tga[14] = (byte) size;
        tga[13] = tga[15] = (byte) (size >> 8);
        tga[16] = 32;
        tga[17] = 8;
        int at = 18;
        for (int y = size - 1; y >= 0; y--) {
            for (int x = 0; x < size; x++) {
                int c = colour[y * size + x];
                tga[at++] = (byte) c;
                tga[at++] = (byte) (c >> 8);
                tga[at++] = (byte) (c >> 16);
                tga[at++] = (byte) (markings ? c >>> 24 : light != null ? light[y * size + x] : 255);
            }
        }
        File to = mine(activity, file), part = new File(to.getPath() + ".part");
        try (OutputStream out = new FileOutputStream(part)) {
            out.write(tga);
        }
        if (!part.renameTo(to)) {
            throw new IOException("cannot save the artwork");
        }
    }

    private static Bitmap asset(Activity activity, String path) throws IOException {
        try (InputStream in = activity.getAssets().open(path)) {
            return BitmapFactory.decodeStream(in);
        }
    }

    /** Writes the archive. Returns false if there is nothing to put in it. */
    static void writePak(Activity activity, boolean smooth, boolean fullSize, boolean effects) throws IOException {
        File pak = new File(activity.getExternalFilesDir(null), "mods.pak");
        File[] mine = mine(activity, "x").getParentFile().listFiles((d, n) -> n.endsWith(".and"));
        List<String> shaders = new ArrayList<>(java.util.Arrays.asList(activity.getAssets().list("shaders")));
        if (!effects) {
            shaders.remove("iron_default_vp.glsl");
            shaders.remove("a8654_distort.and");
        }
        try (ZipOutputStream zip = new ZipOutputStream(new java.io.BufferedOutputStream(new FileOutputStream(pak), 1 << 16))) {
            for (String name : shaders) {
                byte[] data;
                try (InputStream in = activity.getAssets().open("shaders/" + name)) {
                    data = read(in);
                }
                if (name.endsWith("_fp.glsl")) {
                    data = new String(data, "ISO-8859-1").replace("#define FULL_SIZE 1", "#define FULL_SIZE " + (fullSize ? 1 : 0))
                            .replace("#define SMOOTH 1", "#define SMOOTH " + (smooth ? 1 : 0))
                            .replace("#define EFFECTS 1", "#define EFFECTS " + (effects ? 1 : 0)).getBytes("ISO-8859-1");
                }
                add(zip, name, data);
            }
            // The menus, laid out for a 20:9 screen or as they were. patch_lib.py makes the game ask for these names, because
            // it would find the old ones in its own archive first.
            for (String name : new String[] {"MainWide", "HU2"}) {
                try (InputStream in = activity.getAssets().open("menu/" + name + (wide(activity) ? "" : "Old"))) {
                    add(zip, "Iphone5_" + name + ".xxx", read(in));
                }
            }
            for (File f : mine == null ? new File[0] : mine) {
                try (InputStream in = new FileInputStream(f)) {
                    add(zip, f.getName(), read(in));
                }
            }
        }
    }

    static boolean wide(Activity activity) {
        android.graphics.Point p = new android.graphics.Point();
        activity.getWindowManager().getDefaultDisplay().getRealSize(p);
        return Math.max(p.x, p.y) >= 2 * Math.min(p.x, p.y);
    }

    private static void add(ZipOutputStream zip, String name, byte[] data) throws IOException {
        CRC32 crc = new CRC32();
        crc.update(data);
        ZipEntry e = new ZipEntry(name);
        e.setMethod(ZipEntry.STORED);
        e.setSize(data.length);
        e.setCompressedSize(data.length);
        e.setCrc(crc.getValue());
        zip.putNextEntry(e);
        zip.write(data);
        zip.closeEntry();
    }

    private static byte[] read(InputStream in) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        copy(in, out);
        return out.toByteArray();
    }

    private static void copy(InputStream in, OutputStream out) throws IOException {
        byte[] buffer = new byte[1 << 16];
        for (int n; (n = in.read(buffer)) > 0; ) {
            out.write(buffer, 0, n);
        }
    }

    private static void say(Activity activity, String text) {
        Extras.say(activity, text);
    }

    private static void failed(Activity activity, Throwable e) {
        Log.e(TAG, "suit artwork", e);
        say(activity, "Did not work: " + e.getMessage());
    }
}
