package app.anereader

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
}
