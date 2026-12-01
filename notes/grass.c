#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>

extern bool flip(const double p);

void grass_model ( void ) {
    bool rain = flip(0.3);
    bool sprinkler = flip(0.5);
    bool light = flip(0.1);
    bool low = flip(0.2);
    bool other = flip(0.1);

    bool grass_is_wet = (!light && rain) || (!low && sprinkler) || other;
    if( grass_is_wet )
        printf("rain=%c sprinkler=%c light=%c low=%c other=%c\n", 
            rain ? 'T' : 'F', sprinkler ? 'T' : 'F',
            light ? 'T' : 'F', low ? 'T' : 'F', other ? 'T' : 'F'
            );
}
