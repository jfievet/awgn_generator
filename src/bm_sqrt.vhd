-- Functional block of the AWGN Box-Muller generator. VHDL-2008.
-- Registers advance together; synchronous active-low reset has priority.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.bm_rtl_pkg.all;

entity bm_sqrt is
    generic (CONFIG : bm_config_t);
    port (
        aclk, aresetn, advance : in std_logic;
        input_token : in bm_token_t;
        output_token : out bm_token_t
    );
end entity bm_sqrt;

architecture rtl of bm_sqrt is
    constant NS : positive := bm_sqrt_steps(CONFIG);
    constant SQ_IN : natural := 1;
    constant SQ_END : natural := SQ_IN+NS;
    constant T_IN : natural := SQ_END+1;
    signal pipe : bm_pipeline_t(0 to T_IN);
begin
    pipe(0) <= input_token;
    output_token <= pipe(T_IN);
    sqrt_input : process(aclk)
    begin
        if rising_edge(aclk) then
            if aresetn = '0' then pipe(SQ_IN) <= BM_EMPTY_TOKEN;
            elsif advance = '1' then
                pipe(SQ_IN) <= pipe(0);
                pipe(SQ_IN).radicand <= shift_left(fm_uscale(pipe(0).radicand,
                    CONFIG.log_output_frac_bits,CONFIG.sqrt_input_frac_bits,CONFIG.sqrt_input_bits,
                    CONFIG.rounding_mode,CONFIG.overflow_mode),bm_sqrt_rad_shift(CONFIG));
            end if;
        end if;
    end process;

    sqrt_stages : for i in 0 to NS-1 generate
        constant K : natural := SQ_IN+i;
        signal shifted_remainder, trial : bm_u64;
    begin
        shifted_remainder <= (shift_left(pipe(K).remainder_value,2) or
            (shift_right(pipe(K).radicand,2*(NS-1-i)) and to_unsigned(3,64))) and fm_mask(CONFIG.sqrt_remainder_bits);
        trial <= shift_left(pipe(K).root,2) or U_ONE;
        process(aclk)
        begin
            if rising_edge(aclk) then
                if aresetn = '0' then pipe(K+1) <= BM_EMPTY_TOKEN;
                elsif advance = '1' then
                    pipe(K+1) <= pipe(K);
                    if shifted_remainder >= trial then
                        pipe(K+1).remainder_value <= shifted_remainder-trial;
                        pipe(K+1).root <= shift_left(pipe(K).root,1) or U_ONE;
                    else
                        pipe(K+1).remainder_value <= shifted_remainder;
                        pipe(K+1).root <= shift_left(pipe(K).root,1);
                    end if;
                end if;
            end if;
        end process;
    end generate;

    sqrt_round : process(aclk)
    begin
        if rising_edge(aclk) then
            if aresetn = '0' then pipe(T_IN) <= BM_EMPTY_TOKEN;
            elsif advance = '1' then
                pipe(T_IN) <= pipe(SQ_END);
                if CONFIG.rounding_mode /= 0 and pipe(SQ_END).remainder_value > pipe(SQ_END).root then
                    pipe(T_IN).radius <= fm_unsigned(pipe(SQ_END).root+1,CONFIG.sqrt_output_bits,CONFIG.overflow_mode);
                else
                    pipe(T_IN).radius <= fm_unsigned(pipe(SQ_END).root,CONFIG.sqrt_output_bits,CONFIG.overflow_mode);
                end if;
            end if;
        end if;
    end process;

end architecture;
