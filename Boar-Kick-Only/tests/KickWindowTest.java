import ru.voidpe.boarkick.KickWindow;
public class KickWindowTest {
 static void ok(boolean v){if(!v)throw new AssertionError();}
 public static void main(String[] args){
  KickWindow w=new KickWindow(); for(int i=0;i<11;i++)ok(!w.add("a",i*800_000_000L));ok(w.add("a",8_800_000_000L));ok(!w.add("a",9_600_000_000L));
  w=new KickWindow();for(int i=0;i<30;i++)ok(!w.add("a",i));ok(w.add("a",8_000_000_000L));
  w=new KickWindow();for(int i=0;i<11;i++){ok(!w.add("a",i*800_000_000L));ok(!w.add("b",i*800_000_000L));}ok(w.add("b",8_800_000_000L));
  w=new KickWindow();for(int i=0;i<11;i++)ok(!w.add("a",i));ok(!w.add("a",91_000_000_000L));
  w=new KickWindow();for(int i=0;i<11;i++)ok(!w.add("a",1_000_000_000L+i));ok(!w.add("a",0));
  System.out.println("Repeated flag window, isolation, timeout and burst checks passed");
 }
}
