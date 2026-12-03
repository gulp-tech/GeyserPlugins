import ru.voidpe.boar.HitboxWindow;
public class HitboxWindowTest {
    static void no(boolean x){if(x)throw new AssertionError("unexpected flag");}
    static void yes(boolean x){if(!x)throw new AssertionError("missing flag");}
    public static void main(String[] args){
        HitboxWindow w=new HitboxWindow();
        for(int i=0;i<4;i++) no(w.record(true,true,i*100_000_000L));
        yes(w.record(true,true,400_000_000L)); no(w.record(true,true,500_000_000L));
        no(w.record(false,true,600_000_000L));
        for(int i=0;i<4;i++) no(w.record(true,true,1_000_000_000L+i));
        no(w.record(true,false,1_000_000_010L));
        for(int i=0;i<4;i++) no(w.record(true,true,2_000_000_000L+i));
        no(w.record(true,true,8_000_000_000L));
        no(w.record(true,true,1L));
        System.out.println("Hitbox alert window: repeat, reset, timeout and clock reversal verified");
    }
}
