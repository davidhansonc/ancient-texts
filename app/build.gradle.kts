plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.android)
    alias(libs.plugins.kotlin.compose)
}

val manifestUrl: String = providers.gradleProperty("libraryManifestUrl").getOrElse("")
val librarySchema: String = providers.gradleProperty("librarySchema").getOrElse("1")

android {
    namespace = "app.anereader"
    compileSdk = 35

    defaultConfig {
        applicationId = "app.ancienttexts"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        buildConfigField("String", "LIBRARY_MANIFEST_URL", "\"$manifestUrl\"")
        // Highest pack schema_version (pipeline/db.py) this build of the app can read.
        buildConfigField("int", "SUPPORTED_SCHEMA", librarySchema)
    }

    // One fixed signing key for every build, so a new APK installs over the old one (keeping packs and saved data).
    // CI writes signing.jks from the SIGNING_KEYSTORE_B64 secret; without it, the usual per-machine debug key is used.
    val fixedKey = rootProject.file("signing.jks")
    signingConfigs {
        create("fixed") {
            if (fixedKey.exists()) {
                storeFile = fixedKey
                storePassword = System.getenv("SIGNING_PASSWORD")
                keyAlias = "ancienttexts"
                keyPassword = System.getenv("SIGNING_PASSWORD")
            }
        }
    }

    buildTypes {
        debug {
            if (fixedKey.exists()) signingConfig = signingConfigs.getByName("fixed")
        }
        release {
            isMinifyEnabled = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    // src/main/java is shared with the desktop app (../desktop); Android-only code is in src/androidMain.
    sourceSets["main"].java.srcDir("src/androidMain/java")

    // A bundled dev database must stay uncompressed in the APK.
    androidResources {
        noCompress += "db"
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.compose.material3)
    implementation(libs.androidx.navigation.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.kotlinx.coroutines.android)
    debugImplementation(libs.androidx.compose.ui.tooling)
}
