plugins {
    // this is necessary to avoid the plugins to be loaded multiple times
    // in each subproject's classloader
    kotlin("multiplatform").apply(false)
    id("com.android.application").apply(false)
    id("com.android.library").apply(false)
    id("org.jetbrains.compose").apply(false)
}

extra.apply {
    set("kotlin.version", "1.9.24")
    set("agp.version", "8.2.2")
    set("compose.version", "1.6.11")
}
