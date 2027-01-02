package app.anereader.ui

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.key
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import app.anereader.LibraryState
import app.anereader.LibraryViewModel
import kotlinx.coroutines.delay

/** The whole app: setup until the library is installed, then the screens (Android and desktop). */
@Composable
fun AppRoot(vm: LibraryViewModel) {
    val owner = LocalLifecycleOwner.current
    LaunchedEffect(owner) {
        // Sync on coming to the front and every few minutes there; on leaving, send what just changed.
        owner.repeatOnLifecycle(Lifecycle.State.RESUMED) {
            try {
                while (true) { vm.sync.auto(); delay(5 * 60_000L) }
            } finally {
                vm.sync.flush()
            }
        }
    }
    AneTheme {
        Surface(Modifier.fillMaxSize()) {
            when (val s = vm.state) {
                LibraryState.Loading -> Box(Modifier.fillMaxSize(), Alignment.Center) {
                    Waiting()
                }
                is LibraryState.Missing -> SetupScreen(vm, s.error)
                // A new generation (library updated) restarts navigation,
                // since row ids in the old back stack are no longer valid.
                is LibraryState.Ready -> key(s.generation) { AppNav(s.library, vm) }
            }
        }
    }
}
