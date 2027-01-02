package app.anereader.ui

import androidx.compose.animation.EnterTransition
import androidx.compose.animation.ExitTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import app.anereader.LibraryViewModel
import app.anereader.data.Highlight
import app.anereader.data.Library
import app.anereader.data.Work

/** Home -> Group (-> Group ...) -> Work (chapters) -> Reader. Works with one book skip the chapter list. */
@Composable
fun AppNav(library: Library, vm: LibraryViewModel) {
    val nav = rememberNavController()
    val idArg = { name: String -> listOf(navArgument(name) { type = NavType.LongType }) }
    val openWork = { work: Work ->
        if (work.bookCount == 1) nav.navigate("reader/${work.firstBookId}") else nav.navigate("books/${work.id}")
    }

    // A link from another app (MainActivity.takeLink): the reader opens at that passage. The position is
    // saved first, so the reader's usual "restore where you were" lands on it.
    val link = vm.pendingLink
    LaunchedEffect(link) {
        if (link == null) return@LaunchedEffect
        vm.pendingLink = null
        val id = library.findBook(link.workKey, link.bookRef)
            ?: library.workByKey(link.workKey)?.firstBookId
            ?: return@LaunchedEffect
        link.ref?.let { vm.prefs.savePosition(link.workKey, link.bookRef, it) }
        // Show the version the link names, beside the main text if it isn't already on screen.
        link.version?.let { vk ->
            val versions = library.bookContext(id)?.versions.orEmpty()
            val scope = versions.map { it.key }.sorted().joinToString(",")
            val cur = vm.prefs.layers(scope) ?: defaultLayers(versions)
            val mine = vk.substringAfter(Highlight.myVersion(""), "")
            val scroll = vk.substringAfter(Highlight.scrollVersion(""), "")
            when {
                // A highlight in one of your translations, or in a Dead Sea Scroll.
                mine.isNotEmpty() -> {
                    vm.prefs.hiddenRenderings -= mine
                    vm.prefs.saveLayers(scope, cur.copy(parallel = emptyList(), showMine = true))
                    vm.prefs.splitNotes = false
                }
                scroll.isNotEmpty() -> vm.followScroll = scroll
                versions.any { it.key == vk } -> {
                    if (vk == "wlc") vm.followScroll = null
                    if (cur.primary != vk && vk !in cur.parallel.filter { it != cur.primary }.take(1)) {
                        vm.prefs.saveLayers(scope, cur.copy(parallel = listOf(vk) + (cur.parallel - vk)))
                    }
                    if (cur.primary != vk) vm.prefs.splitNotes = false
                }
            }
        }
        // From another app, the passage is the only screen, so the phone's Back button returns to that app.
        if (link.inApp) nav.navigate("reader/$id") else nav.navigate("reader/$id") { popUpTo(nav.graph.id) { inclusive = true } }
    }

    vm.pendingGoTo?.let { q ->
        androidx.compose.runtime.key(q) {
            GoToDialog(library, initial = q, onOpen = { vm.pendingGoTo = null; vm.pendingLink = it.toLink() }, onDismiss = { vm.pendingGoTo = null })
        }
    }

    NavHost(
        nav, startDestination = "home",
        enterTransition = { if (EInk.on) EnterTransition.None else fadeIn(tween(700)) },
        exitTransition = { if (EInk.on) ExitTransition.None else fadeOut(tween(700)) },
    ) {
        composable("home") {
            HomeScreen(
                library = library,
                prefs = vm.prefs,
                onGroup = { nav.navigate("group/$it") },
                onWork = openWork,
                onContinue = { nav.navigate("reader/$it") },
                onSaved = { nav.navigate("saved") },
                onBookmarks = { nav.navigate("bookmarks") },
                onHighlights = { nav.navigate("highlights") },
                onSearch = { nav.navigate("search") },
                onAbout = { nav.navigate("about") },
                onSettings = { nav.navigate("settings") },
                onChat = { nav.navigate(vm.studyTab) },
                onReference = { nav.navigate("reference") },
                onGoTo = { vm.pendingLink = it.toLink() },
            )
        }
        composable("group/{groupId}", idArg("groupId")) { entry ->
            GroupScreen(
                library = library,
                groupId = entry.arguments!!.getLong("groupId"),
                onBack = { nav.popBackStack() },
                onGroup = { nav.navigate("group/$it") },
                onWork = openWork,
            )
        }
        composable("books/{workId}", idArg("workId")) { entry ->
            BooksScreen(
                library = library,
                workId = entry.arguments!!.getLong("workId"),
                onBack = { nav.popBackStack() },
                onBook = { nav.navigate("reader/$it") },
            )
        }
        composable("reader/{bookId}", idArg("bookId")) { entry ->
            ReaderScreen(
                library = library,
                vm = vm,
                bookId = entry.arguments!!.getLong("bookId"),
                // The arrow at the top stays in this app: Home when a link from another app opened the reader.
                onBack = {
                    if (nav.previousBackStackEntry != null) nav.popBackStack()
                    else nav.navigate("home") { popUpTo(nav.graph.id) { inclusive = true } }
                },
                onOpenSettings = { nav.navigate("settings") },
                onOpenChat = { nav.navigate("chat") },
                onOpenReference = { nav.navigate("reference") },
                onOpenSearch = { nav.navigate("search") },
                onOpenHighlights = { nav.navigate("highlights") },
                onGoToBook = { id ->
                    // Replace the current reader rather than stacking chapters.
                    nav.navigate("reader/$id") {
                        popUpTo("reader/{bookId}") { inclusive = true }
                    }
                },
            )
        }
        composable("saved") {
            SavedScreen(
                library = library,
                store = vm.translations,
                syncProblem = vm.sync.problem.takeIf { vm.sync.needsYou },
                onBack = { nav.popBackStack() },
                onOpen = { nav.navigate("reader/$it") },
            )
        }
        composable("bookmarks") {
            BookmarksScreen(
                store = vm.bookmarks,
                syncProblem = vm.sync.problem.takeIf { vm.sync.needsYou },
                onBack = { nav.popBackStack() },
                onOpen = { b -> vm.pendingLink = app.anereader.DeepLink(b.workKey, b.bookRef, b.ref, inApp = true) },
            )
        }
        composable("highlights") {
            HighlightsScreen(
                store = vm.highlights,
                syncProblem = vm.sync.problem.takeIf { vm.sync.needsYou },
                library = library,
                onBack = { nav.popBackStack() },
                onOpen = { h -> vm.pendingLink = app.anereader.DeepLink(h.work, h.from.book, h.from.ref, version = h.version, inApp = true) },
            )
        }
        composable("chat") {
            ChatScreen(
                vm = vm,
                onBack = { nav.popBackStack() },
                onOpenSettings = { nav.navigate("settings") },
                onOpenReference = { nav.navigate("reference") { popUpTo("chat") { inclusive = true } } },
                onOpenSearch = { nav.navigate("search") { popUpTo("chat") { inclusive = true } } },
            )
        }
        composable("reference") {
            ReferenceScreen(
                vm = vm,
                onBack = { nav.popBackStack() },
                onOpenSettings = { nav.navigate("settings") },
                onOpenChat = { nav.navigate("chat") { popUpTo("reference") { inclusive = true } } },
                onOpenSearch = { nav.navigate("search") { popUpTo("reference") { inclusive = true } } },
            )
        }
        composable("search") {
            SearchScreen(
                vm = vm,
                onBack = { nav.popBackStack() },
                onOpenSettings = { nav.navigate("settings") },
                onOpenChat = { nav.navigate("chat") { popUpTo("search") { inclusive = true } } },
                onOpenReference = { nav.navigate("reference") { popUpTo("search") { inclusive = true } } },
                onOpen = { link -> vm.pendingLink = link },
            )
        }
        composable("settings") {
            SettingsScreen(vm = vm, ai = vm.ai, prefs = vm.prefs, backup = vm.keysBackup, onBack = { nav.popBackStack() })
        }
        composable("about") {
            AboutScreen(library = library, vm = vm, onBack = { nav.popBackStack() })
        }
    }
}
