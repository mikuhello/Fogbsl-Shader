import java.nio.file.*;
import java.util.*;
import java.util.regex.*;
import java.util.zip.*;
import org.anarres.cpp.*;
import io.github.douira.glsl_transformer.parser.EnhancedParser;
import io.github.douira.glsl_transformer.ast.node.Version;

// Use the JCPP, ANTLR and glsl-transformer jars bundled with Iris.
// Tests syntax at the declared entry version, before any GL version upgrades.
class IrisSyntax {
    static final Pattern includes = Pattern.compile("(?m)^[ \\t]*#include \"([^\"]+)\"");
    static final Pattern version = Pattern.compile("(?m)^#version (\\d+).*");
    static final Map<String,String> files = new HashMap<>();
    static String expand(String name) {
        var input = Objects.requireNonNull(files.get(name), name);
        return includes.matcher(input).replaceAll(m -> {
            String path = Path.of("/"+name).resolveSibling(m.group(1)).normalize()
                .toString().replace('\\','/').substring(1);
            return Matcher.quoteReplacement(expand(path));
        });
    }
    static void parse(String source) throws Exception {
        var v = version.matcher(source);
        if (!v.find()) throw new IllegalArgumentException("Missing version");
        var parser = new EnhancedParser(true);
        parser.getLexer().version = Version.fromNumber(Integer.parseInt(v.group(1)));
        String text = source.replaceAll("(?m)^[ \\t]*#(?:version|extension|line).*", "");
        try (var cpp = new Preprocessor()) {
            cpp.addMacro("IS_IRIS","1");
            cpp.addMacro("MC_VERSION","260200");
            cpp.addMacro("MC_GL_VERSION","460");
            cpp.addInput(new StringLexerSource(text+"\n", true));
            var result = new StringBuilder();
            for (Token t=cpp.token();t.getType()!=Token.EOF;t=cpp.token()) result.append(t.getText());
            parser.parse(result.toString());
        }
    }
    public static void main(String[] args) throws Exception {
        for (int i: new int[]{120,430}) {
            try {
                parse("#version "+i+"\nlayout(r32ui) coherent uniform uimage2D remoteLightImg;\nvoid main(){}");
                System.out.println("GLSL "+i+" OK");
            } catch(Exception e) {
                System.out.println("GLSL "+i+" "+e);
                if (i==430) throw e;
            }
        }
        try (var z = new ZipFile(args[0])) {
            for(var e: Collections.list(z.entries())) if(e.getName().matches("shaders/.*\\.(glsl|[vcf]sh)"))
                files.put(e.getName().substring(8),new String(z.getInputStream(e).readAllBytes()));
        }
        if (files.containsKey("lib/xe/resolve.glsl")) {
            String entities = expand("world0/gbuffers_entities.vsh");
            try {
                parse(version.matcher(entities).replaceFirst("#version 120"));
                throw new AssertionError("Old entities declaration unexpectedly accepted");
            } catch (org.antlr.v4.runtime.misc.ParseCancellationException ex) {
                if (!ex.getMessage().contains("layout(r32ui) coherent uniform")) throw ex;
                System.out.println("Old entity entry reproduced: "+ex.getMessage());
            }
        }
        int count=0,failed=0;
        for (String name:new TreeSet<>(files.keySet())) {
            if (!name.matches("world.*/.*\\.[vcf]sh")) continue;
            try {parse(expand(name));count++;}
            catch(Exception ex){System.out.println(name+" "+ex);failed++;}
        }
        System.out.println(count+" passed, "+failed+" failed");
        if(failed>0) System.exit(1);
    }
}
