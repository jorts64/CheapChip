function setPWM(value)
{
    document.getElementById("pwmValue").textContent = value;
    fetch("/api/pwm?value=" + value)
        .catch(function(error)
        {
            console.log(error);
        });
}
function setGPIO11(value)
{
    fetch("/api/gpio11?value=" + value)
        .then(function(response)
        {
            return response.json();
        })
        .then(function(data)
        {
            if (data.ok)
            {
                updateGPIO11(data.gpio11);
            }
        })
        .catch(function(error)
        {
            console.log(error);
        });
}
function updateGPIO11(value)
{
    document.getElementById("gpio11").textContent = value;
    var on = document.getElementById("gpioOn");
    var off = document.getElementById("gpioOff");
    if (value == 1)
    {
        on.classList.add("active");
        off.classList.remove("active");
    }
    else
    {
        on.classList.remove("active");
        off.classList.add("active");
    }
}
function updateDigitalInputs(data)
{
    document.getElementById("gpio4").textContent = data.gpio4;
    document.getElementById("gpio5").textContent = data.gpio5;
    document.getElementById("gpio6").textContent = data.gpio6;
}
function updateStatus()
{
    fetch("/api/status")
        .then(function(response)
        {
            return response.json();
        })
        .then(function(data)
        {
            // Entradas digitales
            updateDigitalInputs(data);
            // GPIO11
            updateGPIO11(data.gpio11);
            // PWM12
            document.getElementById("pwmValue").textContent = data.pwm12;
            document.getElementById("pwmSlider").value = data.pwm12;
            // ADC1
            document.getElementById("adcValue").textContent = data.adc1;
            document.getElementById("adcVoltage").textContent =
                data.voltage.toFixed(3);
        })
        .catch(function(error)
        {
            console.log(error);
        });
}
// Actualización inicial
updateStatus();
// Actualización automática cada segundo
setInterval(updateStatus, 1000);
