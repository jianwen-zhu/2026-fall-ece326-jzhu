#include <stdbool.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>

extern void grass_model( void );

bool flip(const double p) {
    return fork() ? true : false;
}

int main(void) {
    int status;
    grass_model();
    while (wait(&status) > 0)
         ;
    return 0;
}
