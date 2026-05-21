import com.learner.runExercise01
import kotlinx.coroutines.runBlocking

fun main() {
    // Exercise 1 — 跑异步对比，不看 UI
    runBlocking {
        runExercise01()
    }
    // 后续练习再切回 Compose UI
    println("\n🏁 Exercise 1 completed.")
}
