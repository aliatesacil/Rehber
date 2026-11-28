#pragma once
#include <stddef.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#define BUILD_ASSERT(x) _Static_assert(x, #x)
#define DT_NODELABEL(x) 0
#define DT_PROP(n,p) DT_##p
#define DT_hw_flow_control 1
#define DT_current_speed 115200
#define DEVICE_DT_GET(x) (&fake_device)
#define K_NO_WAIT 0
#define K_FOREVER -1
#define K_SECONDS(x) ((x)*1000)
#define K_MSEC(x) (x)
struct device { int unused; };
extern struct device fake_device;
struct k_msgq { size_t count,item_size,capacity; uint8_t bytes[4096]; };
struct k_sem { int count; };
struct k_spinlock { int unused; };
typedef int k_spinlock_key_t;
#define K_MSGQ_DEFINE(n,s,c,a) struct k_msgq n = {.item_size=s,.capacity=c}
#define K_THREAD_DEFINE(n,s,fn,a,b,c,p,o,d) static void (*const n)(void*,void*,void*) __attribute__((unused)) = fn
#define K_SEM_DEFINE(n,i,m) struct k_sem n = {i}
int k_msgq_put(struct k_msgq *,const void *,int);
int k_msgq_get(struct k_msgq *,void *,int);
void k_sem_reset(struct k_sem *);
void k_sem_give(struct k_sem *);
int k_sem_take(struct k_sem *,int);
k_spinlock_key_t k_spin_lock(struct k_spinlock *);
void k_spin_unlock(struct k_spinlock *,k_spinlock_key_t);
int64_t k_uptime_get(void);
void k_sleep(int);
bool device_is_ready(const struct device *);
