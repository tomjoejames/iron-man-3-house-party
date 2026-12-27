package com.redmemories.im3;

import android.app.Activity;
import android.app.Application;
import android.os.Bundle;
import com.gameloft.android.ANMP.GloftIMHM.KeyProvider;

/**
 * Android may close the game in the background and later open its screen again without the start screen, which is where the
 * extras are switched on. Then there were no buttons and no music, and Gameloft's logo stayed on top of the menu.
 * The game's own KeyProvider is made before any screen, so this one takes its place (build.sh puts the name, which has to be
 * as long as the old one, into the manifest) and switches the buttons on in that case too.
 */
public final class KeysAndButtonsAfterARestart extends KeyProvider implements Application.ActivityLifecycleCallbacks {
    @Override
    public boolean onCreate() {
        if (getContext().getApplicationContext() instanceof Application) {
            ((Application) getContext().getApplicationContext()).registerActivityLifecycleCallbacks(this);
        }
        return super.onCreate();
    }

    @Override
    public void onActivityCreated(Activity activity, Bundle state) {
        if (activity.getClass().getName().endsWith(".GameActivity")) {
            ModMenu.installButtons(activity);
        }
    }

    @Override
    public void onActivityStarted(Activity activity) {
    }

    @Override
    public void onActivityResumed(Activity activity) {
    }

    @Override
    public void onActivityPaused(Activity activity) {
    }

    @Override
    public void onActivityStopped(Activity activity) {
    }

    @Override
    public void onActivitySaveInstanceState(Activity activity, Bundle state) {
    }

    @Override
    public void onActivityDestroyed(Activity activity) {
    }
}
