package app.anereader.data

import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.util.Base64

/** [passing]: it may well work on the next try, without you doing anything. */
class SyncException(message: String, val passing: Boolean = false) : IOException(message)

/** The few GitHub calls that syncing needs, on one repository. Call from an IO thread. */
class GitHubRepo private constructor(private val token: String, private val base: String, o: JSONObject) {
    val id: String = o.getLong("id").toString()
    val fullName: String = o.getString("full_name")
    val isPrivate: Boolean = o.optBoolean("private")
    private val branch: String = o.optString("default_branch").ifEmpty { "main" }

    /** The newest commit, or null while the repository is empty. */
    fun head(): String? {
        val (code, body) = call(token, "GET", "$base/repos/$fullName/git/ref/heads/$branch")
        if (code == 409 || code == 404) return null
        return JSONObject(ok(code, body)).getJSONObject("object").getString("sha")
    }

    /** Every file at [commit]: path -> sha. */
    fun files(commit: String): Map<String, String> {
        val (code, body) = call(token, "GET", "$base/repos/$fullName/git/trees/$commit?recursive=1")
        val o = JSONObject(ok(code, body))
        if (o.optBoolean("truncated")) throw SyncException("The sync repository has too many files.")
        val tree = o.getJSONArray("tree")
        return (0 until tree.length()).map { tree.getJSONObject(it) }.filter { it.optString("type") == "blob" }
            .associate { it.getString("path") to it.getString("sha") }
    }

    fun read(sha: String): String {
        val (code, body) = call(token, "GET", "$base/repos/$fullName/git/blobs/$sha", accept = "application/vnd.github.raw+json")
        return ok(code, body)
    }

    /** The first commit, which an empty repository needs before [commit] works. */
    fun start() {
        val body = JSONObject().put("message", "Start syncing").put("content", base64(README.toByteArray()))
        val (code, text) = call(token, "PUT", "$base/repos/$fullName/contents/README.md", body)
        if (code != 409 && code != 422) ok(code, text)   // those: another device was first
    }

    /** Write [files] as one commit on top of [parent]. Returns the new commit, or null if [parent] is no longer the newest. */
    fun commit(parent: String, message: String, files: List<Pair<String, ByteArray>>): String? {
        val additions = JSONArray()
        files.forEach { (path, bytes) -> additions.put(JSONObject().put("path", path).put("contents", base64(bytes))) }
        val input = JSONObject()
            .put("branch", JSONObject().put("repositoryNameWithOwner", fullName).put("branchName", branch))
            .put("message", JSONObject().put("headline", message))
            .put("expectedHeadOid", parent)
            .put("fileChanges", JSONObject().put("additions", additions))
        val (code, text) = call(token, "POST", "$base/graphql", JSONObject()
            .put("query", "mutation(\$input: CreateCommitOnBranchInput!) { createCommitOnBranch(input: \$input) { commit { oid } } }")
            .put("variables", JSONObject().put("input", input)))
        val o = JSONObject(ok(code, text))
        o.optJSONObject("data")?.optJSONObject("createCommitOnBranch")?.optJSONObject("commit")?.optString("oid")
            ?.takeIf { it.isNotEmpty() }?.let { return it }
        val error = o.optJSONArray("errors")?.optJSONObject(0)
        if (error?.optString("type") == "STALE_DATA") return null
        if (error?.optString("type") == "FORBIDDEN") throw SyncException(NO_WRITE)
        throw SyncException("GitHub didn't save the changes: ${error?.optString("message") ?: "no reason given"}")
    }

    companion object {
        const val API = "https://api.github.com"
        private const val NO_WRITE = "The token can't write to the sync repository. Give it Contents: Read and write."
        private const val README = "# Ancient Texts sync\n\nBookmarks, saved translations and highlights from the Ancient Texts app, " +
            "kept in step between devices. The app writes these files; older versions are in the history.\n"

        /** [name] is "owner/repository", or just "repository" for one of the token owner's own. */
        fun open(token: String, name: String, base: String = API): GitHubRepo {
            val full = if ('/' in name) name else {
                val (code, body) = call(token, "GET", "$base/user")
                JSONObject(ok(code, body)).getString("login") + "/" + name
            }
            val (code, body) = call(token, "GET", "$base/repos/$full")
            if (code == 404) throw SyncException("No repository $full that this token can open. Create it, or give the token access to it.")
            return GitHubRepo(token, base, JSONObject(ok(code, body)))
        }

        private fun base64(b: ByteArray) = Base64.getEncoder().encodeToString(b)

        private fun ok(code: Int, body: String): String {
            if (code in 200..299) return body
            val message = runCatching { JSONObject(body).optString("message") }.getOrNull().orEmpty()
            val limit = code == 429 || "rate limit" in message
            throw SyncException(
                when {
                    code == 401 -> "GitHub didn't accept the token. It may have expired or been deleted."
                    limit -> "GitHub is asking to slow down. Syncing will go on later."
                    code == 403 -> NO_WRITE
                    code >= 500 -> "GitHub isn't answering properly just now ($code)."
                    else -> "GitHub answered $code: $message"
                },
                passing = limit || code >= 500,
            )
        }

        private fun call(token: String, method: String, url: String, body: JSONObject? = null,
                         accept: String = "application/vnd.github+json"): Pair<Int, String> {
            val conn = URL(url).openConnection() as HttpURLConnection
            try {
                conn.requestMethod = method
                conn.connectTimeout = 15_000
                conn.readTimeout = 60_000
                conn.useCaches = false
                conn.setRequestProperty("Authorization", "Bearer $token")
                conn.setRequestProperty("Accept", accept)
                conn.setRequestProperty("X-GitHub-Api-Version", "2022-11-28")
                conn.setRequestProperty("User-Agent", "ancient-texts")
                if (body != null) {
                    conn.doOutput = true
                    conn.setRequestProperty("Content-Type", "application/json")
                    conn.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
                }
                val code = conn.responseCode
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                return code to (stream?.use { it.readBytes().toString(Charsets.UTF_8) } ?: "")
            } finally {
                conn.disconnect()
            }
        }
    }
}
