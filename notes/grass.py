
from pyos7 import *
import copy

# Implementing fork() system call
class Flip(SystemCall):
    def __init__( self, prob ) :
        self.prob = prob
        
    def handle(self):
        # self.task has task of parent
        cloned_target = copy.deepcopy( self.task.target ) 
        cloned_tid = self.sched.new( cloned_target )
        cloned_task = self.sched.taskmap[cloned_tid]
        cloned_task.sendval = False
        self.task.sendval = True
        self.sched.schedule( self.task )

def grass_model() :
    rain = yield Flip( 0.3 )
    sprinkler = yield Flip( 0.5 )
    light = yield Flip( 0.1 )
    low = yield Flip( 0.2 )
    other = yield Flip( 0.1 )
    grass_is_wet = (not light and rain) or (not low and sprinkler) or other
    if grass_is_wet :
        print( "rain=%s sprinkler=%s light=%s low=%s other=%s" % (rain, sprinkler, light, low, other) )
   
sched = Scheduler()
sched.new( grass_model() )
sched.mainloop()
