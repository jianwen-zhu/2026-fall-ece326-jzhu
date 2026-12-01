/* 
 * FILE: tinyos.h
 * Author: Jianwen Zhu
 */
#ifndef TINYOS_H
#define TINYOS_H

#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>

typedef struct _tiny_context_t tiny_context_t;

typedef void (*tiny_target_t)( tiny_context_t* ctx );

struct _tiny_context_t {
    tiny_context_t* next;
    tiny_target_t target;    /* coroutine */
    int taskid;  /* task ID */
    int size;    /* size of context */
    int state;   /* capture the program point */
    int sendval; /* return value from syscall */
};

/* coroutine macros using Duff's device */

#define crBegin(ctx) switch((ctx)->state) { case 0:
#define crYield(ctx) do { (ctx)->state=__LINE__; return; \
                         case __LINE__:; } while (0)
#define crEnd(ctx) }
#define crFork(ret, ctx) do { (ctx)->state=__LINE__; tiny_clone(ctx); return; case __LINE__:; ret = !!(ctx)->sendval; } while( 0 ) 

/* minimal API */

extern int tiny_spawn( tiny_target_t func, int context_size );
extern int tiny_clone( tiny_context_t* me );

extern void tiny_init( void );
extern void tiny_mainloop( void );
extern void tiny_fini( void );

#endif
