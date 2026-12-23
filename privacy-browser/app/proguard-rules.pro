# GeckoView ships its own consumer rules. SnakeYAML (used by GeckoView to read the
# start-up configuration file) refers to desktop-only java.beans classes.
-dontwarn java.beans.**
-keep class org.yaml.snakeyaml.** { *; }
