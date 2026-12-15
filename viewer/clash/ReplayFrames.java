import org.crforge.realistic.bridge.*;
import org.crforge.core.battle.data.GameTables;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.*;
import java.util.*;

// java -cp 'env/lib/*:realistic/lib/*' ReplayFrames.java TABLES runs/view/scene runs/native/*.json
class ReplayFrames {
  public static void main(String[] args) throws Exception {
    var tables = GameTables.load(Path.of(args[0]));
    var out = Files.createDirectories(Path.of(args[1]));
    var json = new ObjectMapper();
    for (int i=2; i<args.length; i++) {
      var file = Path.of(args[i]);
      var replay = ReplayFile.read(file, tables);
      if (!replay.refusals().isEmpty()) throw new IllegalArgumentException(replay.refusals().toString());
      var player = new ReplayPlayer(replay, tables);
      var session = player.getSession();
      var frames = new ArrayList<Object>();
      var hud = new ArrayList<Object>();
      var attacks = new HashMap<Integer,List<Integer>>();
      Map<Integer,int[]> previous = Map.of();
      BattleFrame frame;
      do {
        frame = BattleAdapter.frame(session);
        var timers = BattleAdapter.attackTimers(session);
        for (var e : frame.entities()) {
          var timer = timers.get(e.id());
          var before = previous.get(e.id());
          // The initial target acquisition starts at 1050ms. Subsequent reloads are strikes.
          if (timer != null && before != null && timer[2] > before[2] && timer[0] > 1050)
            attacks.computeIfAbsent(e.id(), key -> new ArrayList<>()).add(frame.tick());
        }
        previous = timers;
        hud.add(new Object[]{frame.timeMs(),frame.overtime(),frame.elixirRate(),
          frame.sides().stream().map(side -> side.next()==null?"":side.next().name()).toList()});
        frames.add(frame.entities().stream().map(e -> new Object[]{
          e.id(), e.side(), e.name(), e.x(), e.y(), e.hitPoints(), e.maxHitPoints(),
          e.kind(), e.air(), e.deploying(), e.headingX(), e.headingY(), e.radius()
        }).toList());
      } while (player.step());
      json.writeValue(out.resolve(file.getFileName()).toFile(), Map.of(
        "attacks", attacks, "hud", hud, "frames", frames, "hits", player.drainAreaHits(), "winner", frame.winner()));
      System.out.println(file+" "+player.stopReason());
    }
  }
}
