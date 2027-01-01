package app.anereader

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.platform.compositionContext
import androidx.compose.ui.platform.createLifecycleAwareWindowRecomposer
import kotlinx.coroutines.CompletableDeferred
import app.anereader.platform.AppMotion
import app.anereader.platform.Platform
import app.anereader.ui.AppRoot

@OptIn(ExperimentalComposeUiApi::class)
class MainActivity : ComponentActivity() {
    private val vm: LibraryViewModel by viewModels()

    // Runtime permissions the platform layer asks for (AnkiDroid's, for Anki cards)
    private var permissionWait: CompletableDeferred<Boolean>? = null
    private val permissionAsk = registerForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        permissionWait?.complete(ok)
        permissionWait = null
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        Platform.init(this)
        Platform.askPermission = { perm ->
            val wait = CompletableDeferred<Boolean>()
            permissionWait?.complete(false)
            permissionWait = wait
            runOnUiThread { permissionAsk.launch(perm) }
            wait.await()
        }
        super.onCreate(savedInstanceState)
        if (savedInstanceState == null) takeLink(intent)
        enableEdgeToEdge()
        // The composition runs with this app's own animation speed, so that e-ink mode can turn animations off.
        window.decorView.run { compositionContext = createLifecycleAwareWindowRecomposer(AppMotion(applicationContext), lifecycle) }
        setContent { AppRoot(vm) }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        takeLink(intent)
    }

    /** ancienttexts://open?w=bible.MAL&b=3&r=23 -> open Malachi 3 at verse 23 (see AppNav). */
    private fun takeLink(intent: Intent?) {
        if (intent?.action != Intent.ACTION_VIEW) return
        intent.data?.let { vm.openLink(it.toString()) }
    }
}
