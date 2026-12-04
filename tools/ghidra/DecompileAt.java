// Decompiles the functions containing the given addresses; creates them where analysis has not.
// Arguments: <out dir> <hex address>...
import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.mem.Memory;
import java.io.File;
import java.io.PrintWriter;

public class DecompileAt extends GhidraScript {
    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        File out = new File(args[0]);
        out.mkdirs();
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        for (int i = 1; i < args.length; i++) {
            Address at = toAddr(Long.parseUnsignedLong(args[i].replace("0x", ""), 16));
            Function function = getFunctionContaining(at);
            if (function == null) {
                Address start = prologueBefore(at);
                disassemble(start);
                function = createFunction(start, null);
            }
            if (function == null) {
                println("no function at " + at);
                continue;
            }
            DecompileResults result = decompiler.decompileFunction(function, 120, monitor);
            File file = new File(out, args[i] + ".c");
            try (PrintWriter writer = new PrintWriter(file)) {
                writer.println("// " + function.getName() + " @ " + function.getEntryPoint() + " for " + at);
                writer.println(result.getDecompiledFunction() == null ? result.getErrorMessage()
                                                                    : result.getDecompiledFunction().getC());
            }
            println(args[i] + " -> " + function.getEntryPoint() + " " + file);
        }
    }

    // Frame-pointer prologue (push rbp; mov rbp,rsp) after int3 or ret padding.
    private Address prologueBefore(Address at) throws Exception {
        Memory memory = currentProgram.getMemory();
        for (Address a = at; at.subtract(a) < 0x20000; a = a.subtract(1)) {
            if ((memory.getByte(a) & 0xff) == 0x55 && (memory.getByte(a.add(1)) & 0xff) == 0x48
                && (memory.getByte(a.add(2)) & 0xff) == 0x89 && (memory.getByte(a.add(3)) & 0xff) == 0xe5) {
                int before = memory.getByte(a.subtract(1)) & 0xff;
                if (before == 0xcc || before == 0xc3 || before == 0x90) {
                    return a;
                }
            }
        }
        throw new Exception("no prologue before " + at);
    }
}
