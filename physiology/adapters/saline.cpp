// One fixed, aggregate-study interface for the two registered C++ engines.
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

#ifdef USE_BIOGEARS
#include <biogears/engine/BioGearsPhysiologyEngine.h>
#include <biogears/cdm/enums/SEPatientEnums.h>
#include <biogears/cdm/patient/SEPatient.h>
#include <biogears/cdm/patient/actions/SESubstanceCompoundInfusion.h>
#include <biogears/cdm/properties/SEProperties.h>
#include <biogears/cdm/substance/SESubstanceCompound.h>
#include <biogears/cdm/substance/SESubstanceManager.h>
#include <biogears/cdm/system/physiology/SECardiovascularSystem.h>
using namespace biogears;
using Sex = SESex;
#else
#include <PulseEngine.h>
#include <cdm/engine/SEPatientConfiguration.h>
#include <cdm/patient/SEPatient.h>
#include <cdm/patient/actions/SESubstanceCompoundInfusion.h>
#include <cdm/properties/SEScalarFrequency.h>
#include <cdm/properties/SEScalarLength.h>
#include <cdm/properties/SEScalarMass.h>
#include <cdm/properties/SEScalarPressure.h>
#include <cdm/properties/SEScalarTime.h>
#include <cdm/properties/SEScalarVolume.h>
#include <cdm/properties/SEScalarVolumePerTime.h>
#include <cdm/substance/SESubstanceCompound.h>
#include <cdm/substance/SESubstanceManager.h>
#include <cdm/system/physiology/SECardiovascularSystem.h>
using Sex = ePatient_Sex;
#endif

static void record(PhysiologyEngine& engine, const char* phase) {
    const auto* cv = engine.GetCardiovascularSystem();
    if (cv == nullptr) throw std::runtime_error("missing cardiovascular system");
    const std::array<double, 6> readings = {
        cv->GetHeartRate(FrequencyUnit::Per_min),
        cv->GetSystolicArterialPressure(PressureUnit::mmHg),
        cv->GetDiastolicArterialPressure(PressureUnit::mmHg),
        cv->GetMeanArterialPressure(PressureUnit::mmHg),
        cv->GetCardiacOutput(VolumePerTimeUnit::L_Per_min),
        cv->GetHeartStrokeVolume(VolumeUnit::mL)
    };
    std::cout << std::setprecision(std::numeric_limits<double>::max_digits10)
              << "\nSAMPLE " << phase << ' ' << engine.GetSimulationTime(TimeUnit::s);
    for (const double value : readings) std::cout << ' ' << value;
    std::cout << std::endl;
}

int main() {
    double age, height, weight, rest, volume, duration;
    std::string sex;
    if (!(std::cin >> sex >> age >> height >> weight >> rest >> volume >> duration)
        || (sex != "male" && sex != "female") || duration <= 0) return 2;
    try {
#ifdef USE_BIOGEARS
        auto model = CreateBioGearsEngine("saline-bio.log");
        SEPatient configuration(model->GetLogger());
        auto& patient = configuration;
#else
        auto model = CreatePulseEngine();
        SEPatientConfiguration configuration;
        auto& patient = configuration.GetPatient();
#endif
        patient.SetName("SalineStudy");
        patient.SetSex(sex == "male" ? Sex::Male : Sex::Female);
        patient.GetAge().SetValue(age, TimeUnit::yr);
        patient.GetHeight().SetValue(height, LengthUnit::cm);
        patient.GetWeight().SetValue(weight, MassUnit::kg);
        if (!model->InitializeEngine(configuration)) return 3;
        std::cout << "\nSTART " << std::setprecision(std::numeric_limits<double>::max_digits10)
                  << model->GetSimulationTime(TimeUnit::s) << ' '
                  << model->GetTimeStep(TimeUnit::s) << std::endl;
        if (!model->AdvanceModelTime(rest, TimeUnit::min)) return 4;
        record(*model, "before");
        auto* solution = model->GetSubstanceManager().GetCompound("Saline");
        if (solution == nullptr) return 5;
        SESubstanceCompoundInfusion bag(*solution);
        bag.GetBagVolume().SetValue(volume, VolumeUnit::mL);
        bag.GetRate().SetValue(volume / duration, VolumePerTimeUnit::mL_Per_min);
        if (!model->ProcessAction(bag)) return 6;
        if (!model->AdvanceModelTime(duration, TimeUnit::min)) return 7;
        record(*model, "after");
    } catch (const std::exception& error) {
        std::cerr << "engine failure: " << error.what() << std::endl;
        return 8;
    }
    return 0;
}
