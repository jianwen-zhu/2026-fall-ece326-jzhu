
unexplored_future = []

def flip_cps( prob, p, k ) :
    unexplored_future.append( lambda : k(prob*p, True) )
    unexplored_future.append( lambda : k(prob*(1-p), False) )

def sched_mainloop() :    
    while len( unexplored_future ) > 0 :
        task = unexplored_future.pop( 0 )
        task()

def grass_is_wet( prob, rain, light, sprinkler, low, other, k ) :
    if (not light and rain) or (not low and sprinkler) or other :
        k( "%g rain=%s sprinkler=%s light=%s low=%s other=%s" % (prob, rain, sprinkler, light, low, other) )
    
def grass_cps( k ) :
    flip_cps( 1.0, 0.3, lambda prob, rain : 
        flip_cps( prob, 0.5, lambda prob, sprinkler :
            flip_cps( prob, 0.1, lambda prob, light :
                     flip_cps( prob, 0.2, lambda prob, low :
                          flip_cps( prob, 0.1, lambda prob, other :
                              grass_is_wet( prob, rain, light, sprinkler, low, other, k ) )))))

def k_print( s ) :
    print( s )

grass_cps( k_print )
sched_mainloop()
