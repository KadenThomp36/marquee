package dev.kadenthompson.marquee.net

import java.security.MessageDigest

/** Names cache files on disk, so the output has to stay the same between versions. */
fun sha1Hex(text: String): String =
    MessageDigest.getInstance("SHA-1").digest(text.toByteArray()).joinToString("") { "%02x".format(it) }
