# boot.py -- run on boot-up
# helper function for run the main2.py
def run(f = "main2.py"):
    exec(open(f).read(),{"__name__": "__main__"})
