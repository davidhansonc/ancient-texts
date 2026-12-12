package app.anereader

import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Surface
import androidx.compose.runtime.key
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import app.anereader.ui.AppNav
import app.anereader.ui.AneTheme
import app.anereader.ui.SetupScreen

class MainActivity : ComponentActivity() {
    private val vm: LibraryViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (savedInstanceState == null) takeLink(intent)
        enableEdgeToEdge()
        setContent {
            AneTheme {
                Surface(Modifier.fillMaxSize()) {
                    when (val s = vm.state) {
                        LibraryState.Loading -> Box(Modifier.fillMaxSize(), Alignment.Center) {
                            CircularProgressIndicator()
                        }
                        is LibraryState.Missing -> SetupScreen(vm, s.error)
                        // A new generation (library updated) restarts navigation,
                        // since row ids in the old back stack are no longer valid.
                        is LibraryState.Ready -> key(s.generation) { AppNav(s.library, vm) }
                    }
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        takeLink(intent)
    }

    /** anereader://open?w=bible.MAL&b=3&r=23 -> open Malachi 3 at verse 23 (see AppNav). */
    private fun takeLink(intent: Intent?) {
        if (intent == null) return
        val u = intent.data ?: return
        if (intent.action != Intent.ACTION_VIEW || u.scheme != "anereader") return
        if (u.host == "goto") {
            u.getQueryParameter("q")?.takeIf { it.isNotBlank() }?.let { vm.pendingGoTo = it }
            return
        }
        if (u.host != "open") return
        val w = u.getQueryParameter("w")?.takeIf { it.isNotBlank() } ?: return
        vm.pendingLink = DeepLink(w, u.getQueryParameter("b")?.takeIf { it.isNotBlank() }, u.getQueryParameter("r")?.takeIf { it.isNotBlank() })
    }
}
