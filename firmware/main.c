#include "FreeRTOS.h"
#include "task.h"

#include "board.h"
#include "bflb_mtimer.h"
#include "mm.h"
#include "dongle/device_catalog.h"
#include "dongle/settings_store.h"
#include "dongle/usb_ota_service.h"
#ifdef CONFIG_M62_STATUS_LEDS
#include "dongle/status_led.h"
#endif
#define DBG_TAG "MAIN"
#include "log.h"
#include <stdio.h>

#define APP_TASK_STACK_WORDS 2048U
#define APP_TASK_PRIORITY (tskIDLE_PRIORITY + 1U)

static dongle_settings_store_t settings_store;
static dongle_device_catalog_t device_catalog;

static void dongle_app_task(void *argument)
{
    (void)argument;
    if (dongle_catalog_init(&device_catalog) != DONGLE_CATALOG_OK) {
        LOG_E("Unable to initialize device catalog\r\n");
        vTaskDelete(NULL);
        return;
    }

#ifdef CONFIG_M62_STATUS_LEDS
    if (dongle_status_led_start() != pdPASS) {
        LOG_E("Unable to initialize M62 status LEDs\r\n");
    }
#endif

    dongle_store_result_t result = dongle_settings_store_init(&settings_store);
    if (result == DONGLE_STORE_OK) {
        result = dongle_settings_store_load(&settings_store, &device_catalog);
        if (result == DONGLE_STORE_NOT_FOUND) {
            LOG_I("No saved device settings; using defaults\r\n");
        } else if (result != DONGLE_STORE_OK) {
            LOG_E("Unable to load device settings: %d\r\n", result);
        }
    } else {
        LOG_E("Unable to initialize settings storage: %d\r\n", result);
    }

    if (dongle_usb_ota_service_start(&device_catalog, &settings_store) !=
        pdPASS) {
        LOG_E("Unable to initialize native USB OTA service\r\n");
    }

    LOG_I("Dongle firmware scaffold running with FreeRTOS\r\n");
    vTaskDelete(NULL);
}

int main(void)
{
    board_init();

    if (xTaskCreate(dongle_app_task, "dongle", APP_TASK_STACK_WORDS, NULL,
                    APP_TASK_PRIORITY, NULL) != pdPASS) {
        LOG_E("Unable to create dongle task\r\n");
        return 1;
    }

    vTaskStartScheduler();
    LOG_E("FreeRTOS scheduler returned\r\n");
    return 1;
}

void vApplicationIdleHook(void)
{
    __asm volatile("wfi");
}

uint32_t dongle_runtime_stats_ticks(void)
{
    return (uint32_t)bflb_mtimer_get_time_us();
}

void vAssertCalledAt(const char *file, int line)
{
    taskDISABLE_INTERRUPTS();
    const char *task_name = "pre-sched";
    if (xTaskGetSchedulerState() != taskSCHEDULER_NOT_STARTED) {
        TaskHandle_t cur = xTaskGetCurrentTaskHandle();
        if (cur != NULL) {
            task_name = pcTaskGetName(cur);
        }
    }
    printf("[FATAL] configASSERT failed at %s:%d (task=%s)\r\n",
           file ? file : "?", line, task_name ? task_name : "?");
    for (;;) {
    }
}

void vAssertCalled(void)
{
    vAssertCalledAt("unknown", 0);
}

void vApplicationStackOverflowHook(TaskHandle_t xTask, char *pcTaskName)
{
    (void)xTask;
    taskDISABLE_INTERRUPTS();
    printf("[FATAL] Stack overflow in task %s\r\n",
           pcTaskName ? pcTaskName : "?");
    for (;;) {
    }
}

void vApplicationMallocFailedHook(void)
{
    taskDISABLE_INTERRUPTS();
    printf("[FATAL] FreeRTOS malloc failed (free=%u)\r\n",
           (unsigned)kfree_size(0));
    for (;;) {
    }
}

void dongle_log_runtime_stats(void)
{
    static size_t min_free_seen = SIZE_MAX;
    const size_t free_now = kfree_size(0);
    if (free_now < min_free_seen) {
        min_free_seen = free_now;
    }
    printf("[STATS] heap free=%u min_ever=%u up_s=%lu\r\n",
           (unsigned)free_now,
           (unsigned)min_free_seen,
           (unsigned long)(bflb_mtimer_get_time_us() / 1000000ULL));
#if (configUSE_TRACE_FACILITY == 1) && (configGENERATE_RUN_TIME_STATS == 1)
    static char stats_buf[1024];
    vTaskList(stats_buf);
    printf("[STATS] Task\t\tState\tPrio\tStack\tNum\r\n%s", stats_buf);
    vTaskGetRunTimeStats(stats_buf);
    printf("[STATS] Task\t\tAbs Time\t%% Time\r\n%s", stats_buf);
#endif
}
