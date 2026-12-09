// Fixtures for test-waits.yml.
#include <chrono>
#include <thread>

using namespace std::chrono_literals;

void fixed_wait() {
  // ruleid: medkit-test-sleep-for-outside-loop
  std::this_thread::sleep_for(500ms);
}

bool polling(bool (*ready)()) {
  while (!ready()) {
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
  do {
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  } while (!ready());
  return true;
}

bool state_checked(bool (*ready)(), std::chrono::steady_clock::time_point deadline) {
  while (!ready() && std::chrono::steady_clock::now() < deadline) {
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
  bool done = false;
  for (int i = 0; i < 150 && !done; ++i) {
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
    done = ready();
  }
  return done;
}

bool early_exit(bool (*ready)()) {
  for (int i = 0; i < 30; ++i) {
    if (ready()) break;
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
  while (true) {
    if (ready()) return true;
    // ok: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
}

void fixed_loops() {
  int i = 0;
  while (i++ < 3) {
    // ruleid: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
  for (int i = 0; i < 3; ++i) {
    // ruleid: medkit-test-sleep-for-outside-loop
    std::this_thread::sleep_for(10ms);
  }
  // ruleid: medkit-test-sleep-for-outside-loop
  std::this_thread::sleep_until(std::chrono::steady_clock::now() + 1s);
  // ruleid: medkit-test-sleep-for-outside-loop
  rclcpp::sleep_for(100ms);
  // ruleid: medkit-test-sleep-for-outside-loop
  usleep(1000);
}
