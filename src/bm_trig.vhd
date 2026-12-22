-- Functional block of the AWGN Box-Muller generator. VHDL-2008.
-- Registers advance together; synchronous active-low reset has priority.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.bm_rtl_pkg.all;
use work.bm_rtl_constants_pkg.all;

entity bm_trig is
    generic (CONFIG : bm_config_t);
    port (
        aclk, aresetn, advance : in std_logic;
        input_token : in bm_token_t;
        output_token : out bm_token_t
    );
end entity bm_trig;

architecture rtl of bm_trig is
    signal trig_pipe : bm_pipeline_t(0 to CONFIG.trig_iterations+1);
begin
    trig_pipe(0) <= input_token;
    output_token <= trig_pipe(CONFIG.trig_iterations+1);

    trig_initialize : process(aclk)
    begin
        if rising_edge(aclk) then
            if aresetn = '0' then trig_pipe(1) <= BM_EMPTY_TOKEN;
            elsif advance = '1' then
                trig_pipe(1) <= trig_pipe(0);
                trig_pipe(1).x <= signed(fm_constant(BM_INVERSE_GAIN_Q60(CONFIG.trig_iterations),CONFIG.trig_const_frac_bits,CONFIG.trig_x_frac_bits));
                trig_pipe(1).y <= (others => '0');
                trig_pipe(1).z <= signed(fm_uscale(trig_pipe(0).phase and fm_mask(CONFIG.u2_bits-2),
                    CONFIG.u2_bits,CONFIG.trig_z_frac_bits,CONFIG.trig_z_bits-1,0,0));
                trig_pipe(1).quadrant <= resize(shift_right(trig_pipe(0).phase,CONFIG.u2_bits-2),2);
            end if;
        end if;
    end process;

    trig_stages : for i in 0 to CONFIG.trig_iterations-1 generate
        constant K : natural := 1+i;
        constant ANGLE : bm_s64 := signed(fm_constant(BM_ATAN_TURN_Q60(i),CONFIG.trig_const_frac_bits,CONFIG.trig_z_frac_bits));
    begin
        process(aclk)
        begin
            if rising_edge(aclk) then
                if aresetn = '0' then trig_pipe(K+1) <= BM_EMPTY_TOKEN;
                elsif advance = '1' then
                    trig_pipe(K+1) <= trig_pipe(K);
                    if trig_pipe(K).z >= 0 then
                        trig_pipe(K+1).x <= fm_wrap(trig_pipe(K).x-shift_right(trig_pipe(K).y,i),CONFIG.trig_x_bits);
                        trig_pipe(K+1).y <= fm_wrap(trig_pipe(K).y+shift_right(trig_pipe(K).x,i),CONFIG.trig_y_bits);
                        trig_pipe(K+1).z <= fm_wrap(trig_pipe(K).z-ANGLE,CONFIG.trig_z_bits);
                    else
                        trig_pipe(K+1).x <= fm_wrap(trig_pipe(K).x+shift_right(trig_pipe(K).y,i),CONFIG.trig_x_bits);
                        trig_pipe(K+1).y <= fm_wrap(trig_pipe(K).y-shift_right(trig_pipe(K).x,i),CONFIG.trig_y_bits);
                        trig_pipe(K+1).z <= fm_wrap(trig_pipe(K).z+ANGLE,CONFIG.trig_z_bits);
                    end if;
                end if;
            end if;
        end process;
    end generate;

end architecture;
