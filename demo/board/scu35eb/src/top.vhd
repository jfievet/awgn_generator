library IEEE;
use IEEE.std_logic_1164.all;
use IEEE.numeric_std.all;
entity top is
    generic (
        simu   : integer := 0;
        target : integer := 1; -- 0: altera, 1: xilinx
        trng   : boolean := FALSE;
        sdram  : boolean := FALSE -- works with de0 sdram
    );
    port (
        SYSTEM_R_CLK_P  : in std_logic;
        SYSTEM_R_CLK_N  : in std_logic;
        GPIO_SW_N       : in std_logic;
        LED1_BLUE       : out std_logic;  --LED BLUE
        SHIELD_DIO_1    : out std_logic;  --UART_TX pin
        SHIELD_DIO_0    : in std_logic    --UART RX pin    
    );
end entity top;

architecture rtl of top is

    component IBUFDS
        port (
            O  : out std_logic;
            I  : in std_logic;
            IB : in std_logic
        );
    end component;


    constant USE_ASYNC_RESET            : boolean   := FALSE;
    constant USE_SYNC_RESET             : boolean   := FALSE;
    constant ASYNC_RESET_ACTIVE         : std_logic := '1';
    constant SYNC_RESET_ACTIVE          : std_logic := '1';
    constant clock_frequency            : natural := 200_000_000;
    constant uart_clock_divider         : natural := 100;

    --------------------------------------------------------
    -- Global
    --------------------------------------------------------
    signal ext_clock  : std_logic;
    signal rst        : std_logic;
    signal clk_main   : std_logic;
    signal rst_main   : std_logic;
    signal rst_n_main : std_logic;

    --------------------------------------------------------
    -- NCO generation signals
    --------------------------------------------------------
    signal nco_accu            : unsigned(31 downto 0);
    signal nco_accu_incr_const : unsigned(31 downto 0) := to_unsigned(43, 32);
    signal nco_accu_incr       : unsigned(31 downto 0) := nco_accu_incr_const;
    signal nco_clock           : std_logic;
    signal nco_clock_d1        : std_logic;
    signal nco_clock_top       : std_logic;

    --------------------------------------------------------
    -- Misc signals
    --------------------------------------------------------
    -- UART synchronization
    signal uart_rxd_d1 : std_logic;
    signal uart_rxd_d2 : std_logic;

    signal soft_reset : std_logic;

begin
    rst <= GPIO_SW_N;
    
    --//////////////////////////////////////////////////////////////////////////////////////////--
    --  IBUFDS for the differential clock
    --//////////////////////////////////////////////////////////////////////////////////////////--

    -- https://docs.amd.com/r/en-US/ug974-vivado-ultrascale-libraries/IBUFDS

    -- IBUFDS: Differential Input Buffer
    --         UltraScale
    -- Xilinx HDL Language Template, version 2025.2

    -------------------------------------------
    IBUFDS_inst : IBUFDS
    -------------------------------------------
    port map (
       O => ext_clock,                  -- 1-bit output: Buffer output
       I => SYSTEM_R_CLK_P,             -- 1-bit input: Diff_p buffer input (connect directly to top-level port)
       IB => SYSTEM_R_CLK_N             -- 1-bit input: Diff_n buffer input (connect directly to top-level port)
    );

    -- End of IBUFDS_inst instantiation

    --------------------------------------------------------
    -- Clock and reset generation
    --------------------------------------------------------
    clk_rst_gen_inst : entity work.clk_rst_gen
        generic map(
            simu   => simu,
            target => target
        )
        port map
        (
            clk   => ext_clock,
            rst   => rst,
            clk0  => clk_main,
            rst0  => rst_main,
            rstn0 => rst_n_main
    
    );

    --------------------------------------------------------
    --NCO
    --------------------------------------------------------
nco_pro : process (clk_main, rst_main)
        begin
        if (rst_main = '1') then
            nco_accu      <= (others => '0');
            nco_clock     <= '0';
            nco_clock_d1  <= '0';
            nco_clock_top <= '0';
            nco_accu_incr <= nco_accu_incr_const;
            elsif rising_edge(clk_main) then
            nco_accu     <= nco_accu + nco_accu_incr;
                nco_clock    <= nco_accu(31);
                nco_clock_d1 <= nco_clock;
            if nco_clock = '1' and nco_clock_d1 = '0' then
                nco_clock_top <= not(nco_clock_top);
            end if;
        end if;
    end process;

    --------------------------------------------------------
    --Outputs
    --------------------------------------------------------   
    LED1_BLUE <= nco_clock_top;
    
    
    ----------------------------------------------------------------------------------------------------------
    -- Top Integration
    ----------------------------------------------------------------------------------------------------------

    top_integration_inst : entity work.top_integration
        generic map (
            clock_frequency    => clock_frequency,
            use_async_reset    => USE_ASYNC_RESET,
            use_sync_reset     => USE_SYNC_RESET,
            async_reset_active => ASYNC_RESET_ACTIVE,
            sync_reset_active  => SYNC_RESET_ACTIVE,
            uart_clock_divider => uart_clock_divider
        )
        port map (
            clock              => clk_main,
            async_reset        => rst_main,
            sync_reset         => rst_main,

            -- External AXI-Lite interface unused
            s_axi_awvalid      => '0',
            s_axi_awready      => open,
            s_axi_awaddr       => (others => '0'),

            s_axi_wvalid       => '0',
            s_axi_wready       => open,
            s_axi_wdata        => (others => '0'),
            s_axi_wstrb        => (others => '0'),

            s_axi_bvalid       => open,
            s_axi_bready       => '0',
            s_axi_bresp        => open,

            s_axi_arvalid      => '0',
            s_axi_arready      => open,
            s_axi_araddr       => (others => '0'),

            s_axi_rvalid       => open,
            s_axi_rready       => '0',
            s_axi_rdata        => open,
            s_axi_rresp        => open,

            -- System control
            soft_reset         => soft_reset,

            -- UART interface
            uart_txd           => SHIELD_DIO_1,
            uart_rxd           => uart_rxd_d2,

            -- Error monitoring
            timeout_error_flag => open
        );

    -- UART assignments
    sync_pr : process (clk_main, rst_main)
    begin
        if (rst_main='1')  then
            uart_rxd_d1 <= '1';
            uart_rxd_d2 <= '1';
        elsif rising_edge(clk_main) then
            uart_rxd_d1 <= SHIELD_DIO_0;
            uart_rxd_d2 <= uart_rxd_d1;
        end if;
    end process;
        
end rtl;