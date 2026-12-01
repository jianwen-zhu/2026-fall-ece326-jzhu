/* 
 * FILE: tinyos.c
 * Author: Jianwen Zhu
 */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
     
#include "tinyos.h"

static tiny_context_t* _task_head;
static int             _task_id;

static tiny_context_t* task_push( tiny_context_t* task ) {
    task->next = _task_head;
    _task_head = task;
}

static tiny_context_t* task_pop( void ) {
    tiny_context_t* task;

    task = _task_head;
    if( task )
        _task_head = task->next;
    return task;
}

int tiny_spawn( tiny_target_t func, int context_size ) {
    tiny_context_t*  ctx;

    ctx = malloc( context_size );
    if( ctx == NULL ) return -1;

    ctx->size = context_size;
    ctx->state = 0;
    ctx->target = func;
    ctx->taskid = _task_id ++;
    ctx->sendval = -1;
    task_push( ctx );

    return 0;
}

int tiny_clone( tiny_context_t* me ) {
    tiny_context_t* clone;

    clone = malloc( me->size );
    if( clone == NULL )
        return -1;
    memmove( (void*)clone, (void*)me, me->size );
    clone->taskid = _task_id ++;    
    clone->sendval = 0;
    task_push( clone );

    me->sendval = clone->taskid;
    task_push( me );

    return 0;          
}

void tiny_init( void ) {
    _task_head = NULL;
    _task_id = 0;
}
              
void tiny_mainloop( void ) {
    tiny_context_t* task;
    
    while( (task = task_pop()) )
        task->target( task );
}

void tiny_fini( void ) {
}
