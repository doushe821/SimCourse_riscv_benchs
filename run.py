from m5.objects import *
import m5
import sys
import argparse

class Args:
    pass

parser = argparse.ArgumentParser(
                    prog='Run',
                    description='runs',
                    epilog='with decent pace'
                    )

parser.add_argument('filename')
parser.add_argument('--branch-predictor', default='TAGE_SC_L_')
parser.add_argument('--cache-policy', default='LRURP()')
parser.add_argument('--cache-size', default="2kB")
parser.add_argument('--history-size', default="64KB")

args = Args()
parser.parse_args(namespace=args)

branch_predictor=args.branch_predictor
cache_policy=args.cache_policy
cache_size=args.cache_size
if branch_predictor == 'TAGE_SC_L_':
    branch_predictor+= (args.history_size + "()")

system = System()

system.clk_domain = SrcClockDomain(clock="2GHz", voltage_domain=VoltageDomain())
system.mem_mode = "timing"
system.mem_ranges = [AddrRange("8192MiB")]

system.cpu = RiscvO3CPU()

system.membus = SystemXBar()

class L1Cache(Cache):
    assoc = 2
    tag_latency = 2
    data_latency = 2
    response_latency = 2
    mshrs = 8
    tgts_per_mshr = 20

class L1ICache(L1Cache):
    size = cache_size

class L1DCache(L1Cache):
    size = cache_size

system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()

system.cpu.icache_port = system.cpu.icache.cpu_side
system.cpu.dcache_port = system.cpu.dcache.cpu_side

system.cpu.icache.mem_side = system.membus.cpu_side_ports
system.cpu.dcache.mem_side = system.membus.cpu_side_ports

print("running with cache policy:")
print(cache_policy)
system.cpu.icache.replacement_policy=eval(cache_policy)
system.cpu.dcache.replacement_policy=eval(cache_policy)

system.cpu.createInterruptController()

system.mem_ctrl = MemCtrl()
system.mem_ctrl.dram = DDR3_1600_8x8()
system.mem_ctrl.dram.range = system.mem_ranges[0]
system.mem_ctrl.port = system.membus.mem_side_ports

system.system_port = system.membus.cpu_side_ports

binary = args.filename

system.workload = SEWorkload.init_compatible(binary)

process = Process()
process.cmd = [binary]
system.cpu.workload = process
system.cpu.createThreads()

root = Root(full_system=False, system=system)

system.cpu.branchPred = BranchPredictor(
    conditionalBranchPred=eval(branch_predictor),
)
m5.instantiate()

print("Starting simulation...")
exit_event = m5.simulate(170920000)

print(f"Exiting at tick {m5.curTick()} because {exit_event.getCause()}")
