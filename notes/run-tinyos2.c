#include <stdbool.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>

#include "tinyos.h"

typedef struct {
    tiny_context_t base;
    bool rain;
    bool sprinkler;
    bool light;
    bool low;
    bool other;
    double prob;  // newly added
} grass_context_t;

#define GRASS_CONTEXT(ctx) ((grass_context_t*)ctx)

#define FLIP( p, ret ) do { crFork(ret, ctx); GRASS_CONTEXT(ctx)->prob *= ret ? p : (1-p); } while( 0 )

void grass_model ( tiny_context_t* ctx ) {
    grass_context_t*  me = GRASS_CONTEXT(ctx);

    crBegin( ctx );
    me->prob = 1.0;

    FLIP( 0.3, me->rain );
    FLIP( 0.5, me->sprinkler );
    FLIP( 0.1, me->light );
    FLIP( 0.2, me->low );
    FLIP( 0.1, me->other );

    bool grass_is_wet = (!me->light && me->rain) || (!me->low && me->sprinkler) || me->other;
    if( grass_is_wet )
        printf("%g rain=%c sprinkler=%c light=%c low=%c other=%c\n", me->prob, 
            me->rain ? 'T' : 'F', me->sprinkler ? 'T' : 'F',
            me->light ? 'T' : 'F', me->low ? 'T' : 'F', me->other ? 'T' : 'F'
            );

    crEnd( ctx );
}

int main(void) {
    tiny_init();
    tiny_spawn( grass_model, sizeof(grass_context_t) );
    tiny_mainloop();
    tiny_fini();
    return 0;
}
