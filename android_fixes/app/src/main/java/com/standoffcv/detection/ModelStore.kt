package com.standoffcv.detection

import android.content.Context
import android.util.Log
import java.io.File
import java.io.FileInputStream
import java.io.IOException
import java.nio.MappedByteBuffer
import java.nio.channels.FileChannel

/**
 * Готовит файл модели на диске.
 *
 * Нативному TFLite C API нужен настоящий путь к файлу (TfLiteModelCreateFromFile
 * делает mmap), а модель лежит в assets APK. Поэтому один раз копируем её в
 * cacheDir и дальше работаем с файлом — модель не висит в памяти постоянно.
 */
object ModelStore {

    private const val TAG = "ModelStore"

    /**
     * Возвращает готовый файл модели или null, если что-то пошло не так.
     * Если файл уже существует и не пустой (в том числе подложен вручную),
     * не перезаписываем его из assets.
     */
    fun materialize(context: Context, assetName: String): File? {
        return try {
            val dir = File(context.cacheDir, "models")
            if (!dir.exists() && !dir.mkdirs()) {
                Log.e(TAG, "Не удалось создать каталог ${dir.absolutePath}")
                return null
            }

            val target = File(dir, assetName)

            // Если файл уже есть и не пустой, используем его (позволяет подменять модели без перезатирания)
            if (target.exists() && target.length() > 0L) {
                return target
            }

            context.assets.open(assetName).use { input ->
                target.outputStream().use { output -> input.copyTo(output) }
            }

            Log.i(TAG, "Модель скопирована в ${target.absolutePath} (${target.length()} байт)")
            target
        } catch (e: Exception) {
            Log.e(TAG, "Не удалось подготовить модель $assetName", e)
            null
        }
    }

    /**
     * Тот же файл модели, но как MappedByteBuffer — так его ждёт Interpreter
     * из tensorflow-lite (запасной Kotlin-путь). Раньше это делал FileUtil из
     * tensorflow-lite-support; библиотеку убрали, поэтому mmap здесь свой.
     */
    fun materializeMapped(context: Context, assetName: String): MappedByteBuffer? {
        val file = materialize(context, assetName) ?: return null
        return try {
            FileInputStream(file).use { stream ->
                stream.channel.map(FileChannel.MapMode.READ_ONLY, 0, file.length())
            }
        } catch (e: Exception) {
            Log.e(TAG, "Не удалось отобразить модель $assetName в память", e)
            null
        }
    }

    private fun assetSize(context: Context, assetName: String): Long {
        return try {
            context.assets.openFd(assetName).use { it.length }
        } catch (e: IOException) {
            -1L
        }
    }
}
